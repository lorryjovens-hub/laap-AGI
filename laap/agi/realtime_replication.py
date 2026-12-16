"""V7.3b authenticated continuity replication and read-only body sessions.

Root signing key is supplied by the trusted host, not generated/stored here.
LAIP-compatible Ed25519 public key encoding. Signed exact UTF-8 bytes avoid
cross-language JSON canonicalization ambiguity. This is not a network server,
device actuator lease, or a distributed consensus protocol.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import secrets
import sqlite3
import time
from dataclasses import dataclass

from laap.agi.realtime_continuity import StreamLedger, StreamEvent, ZERO, MAX_EVENTS, check_payload, reduce_state, empty_state, digest, hash_id
from laap.agi.realtime_gateway import parse_json
from laap.agi.realtime_sac import canonical, ident

DOMAIN = b"LAAP-CS2-V1\x00"
MAX_PACKET = 1024 * 1024
MAX_BATCH = 32


class AuthError(ValueError):
    pass


def b64(data):
    return base64.b64encode(data).decode("ascii")


def unb64(value, size=None, limit=MAX_PACKET):
    if type(value) is not str or len(value) > ((limit+2)//3)*4:
        raise AuthError("invalid encoded field")
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error):
        raise AuthError("invalid encoded field") from None
    if len(raw)>limit or b64(raw) != value or (size is not None and len(raw)!=size):
        raise AuthError("invalid encoded field")
    return raw


def public_key(value):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    if type(value) is not str or not value.startswith("ed25519:"):
        raise AuthError("invalid LAIP public key")
    return Ed25519PublicKey.from_public_bytes(unb64(value[8:],32,32))


def export_public(key):
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    return "ed25519:"+b64(key.public_bytes(Encoding.Raw,PublicFormat.Raw))


def sign(key, payload):
    raw=canonical(payload).encode("utf-8")
    if len(raw)>MAX_PACKET:
        raise AuthError("signed payload too large")
    return {"payload":b64(raw),"signature":b64(key.sign(DOMAIN+raw))}


def verify(key, packet):
    from cryptography.exceptions import InvalidSignature
    if type(packet) is not dict or set(packet)!={"payload","signature"}:
        raise AuthError("invalid signed envelope")
    raw=unb64(packet["payload"])
    signature=unb64(packet["signature"],64,64)
    try:
        key.verify(signature,DOMAIN+raw)
        obj=parse_json(raw)
        if type(obj) is not dict or canonical(obj).encode("utf-8")!=raw:
            raise ValueError
        return obj
    except (InvalidSignature,ValueError,TypeError,UnicodeError,RecursionError):
        raise AuthError("invalid signature or payload") from None


def token():
    return secrets.token_hex(32)


def seconds(value,maximum):
    if type(value) is not int or not 1<=value<=maximum:
        raise AuthError("invalid lifetime")
    return value


def exact(obj,keys):
    if type(obj) is not dict or set(obj)!=set(keys.split()):
        raise AuthError("unexpected signed message")
    return obj


def now_int(clock):
    value=clock()
    if type(value) is not int or not 0<=value<2**53-3600:
        raise AuthError("invalid trusted clock")
    return value


@dataclass(frozen=True,slots=True)
class Session:
    id: str
    body: str
    epoch: int
    expires: int


class Authority:
    """One trusted brain, persistent enrolled keys and per-body session epochs.

    Sessions permit reading continuity metadata only. Every request proves
    possession of the enrolled key with a strictly increasing counter.
    No bearer-token-only session and no root key on a body.
    """
    def __init__(self,path,identity,root_key,*,clock=lambda:int(time.time())):
        self.identity=ident(identity)
        self.root_key=root_key
        self.root_public=export_public(root_key.public_key())
        self.clock=clock
        self.db=sqlite3.connect(path)
        try:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA synchronous=FULL")
            with self.db:
                self.db.execute("CREATE TABLE IF NOT EXISTS cs_root (identity TEXT PRIMARY KEY, public TEXT NOT NULL)")
                row=self.db.execute("SELECT identity,public FROM cs_root").fetchall()
                if not row:
                    self.db.execute("INSERT INTO cs_root VALUES (?,?)",(self.identity,self.root_public))
                elif row!=[(self.identity,self.root_public)]:
                    raise AuthError("root pin mismatch")
                self.db.execute("""CREATE TABLE IF NOT EXISTS cs_body (
                    body TEXT PRIMARY KEY, public TEXT NOT NULL, epoch INTEGER NOT NULL,
                    revoked INTEGER NOT NULL, challenge TEXT, challenge_until INTEGER,
                    session TEXT UNIQUE, expires INTEGER, counter INTEGER NOT NULL
                )""")
                # Restart invalidates all outstanding challenges and sessions.
                self.db.execute("UPDATE cs_body SET epoch=epoch+1,challenge=NULL,"
                                "challenge_until=NULL,session=NULL,expires=NULL,counter=0")
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def enroll(self,body,key):
        """Explicit local administrator action; never exposed to model or body."""
        ident(body)
        public_key(key)
        with self.db:
            if self.db.execute("SELECT COUNT(*) FROM cs_body").fetchone()[0]>=64:
                raise AuthError("body enrollment limit")
            if self.db.execute("SELECT 1 FROM cs_body WHERE public=?",(key,)).fetchone():
                raise AuthError("device key already enrolled")
            self.db.execute("INSERT INTO cs_body VALUES (?,?,0,0,NULL,NULL,NULL,NULL,0)",(body,key))

    def challenge(self,body):
        stamp=now_int(self.clock)
        with self.db:
            row=self.db.execute("SELECT revoked,challenge,challenge_until FROM cs_body WHERE body=?",
                                (body,)).fetchone()
            if not row or row[0]:
                raise AuthError("body not enrolled")
            # Unauthenticated challenge fetches cannot overwrite a live nonce.
            if row[1] and stamp<row[2]:
                nonce,expires=row[1],row[2]
            else:
                nonce,expires=token(),stamp+30
                self.db.execute("UPDATE cs_body SET challenge=?,challenge_until=? WHERE body=?",
                                (nonce,expires,body))
        return sign(self.root_key,{"type":"body.challenge","identity":self.identity,"body":body,
                "nonce":nonce,"expires":expires})

    def open(self,body,proof,*,ttl=120):
        ttl=seconds(ttl,300)
        stamp=now_int(self.clock)
        with self.db:
            row=self.db.execute("SELECT public,epoch,revoked,challenge,challenge_until FROM cs_body WHERE body=?",
                                (body,)).fetchone()
            if not row or row[2] or not row[3] or stamp>=row[4]:
                raise AuthError("challenge unavailable")
            obj=verify(public_key(row[0]),proof)
            expected={"type":"body.proof","identity":self.identity,"body":body,
                      "nonce":row[3],"expires":row[4]}
            if obj!=expected:
                raise AuthError("challenge proof mismatch")
            sid=token()
            result=self.db.execute("UPDATE cs_body SET epoch=epoch+1,challenge=NULL,"
                "challenge_until=NULL,session=?,expires=?,counter=0 "
                "WHERE body=? AND challenge=? AND epoch=? AND revoked=0",
                (sid,stamp+ttl,body,row[3],row[1]))
            if result.rowcount!=1:
                raise AuthError("challenge consumed")
        return sign(self.root_key,{"type":"body.session","identity":self.identity,
            "body":body,"session":sid,"epoch":row[1]+1,"expires":stamp+ttl,
            "challenge":row[3],"scope":"continuity.read"})

    def revoke(self,body):
        with self.db:
            result=self.db.execute("UPDATE cs_body SET revoked=1,epoch=epoch+1,"
                "session=NULL,expires=NULL,challenge=NULL,challenge_until=NULL,counter=0 WHERE body=?",(body,))
            if result.rowcount!=1:
                raise AuthError("unknown body")

    def end(self,body):
        with self.db:
            result=self.db.execute("UPDATE cs_body SET epoch=epoch+1,session=NULL,"
                "expires=NULL,challenge=NULL,challenge_until=NULL,counter=0 WHERE body=?",(body,))
            if result.rowcount!=1:
                raise AuthError("unknown body")

    def batch(self,body,request,ledger:StreamLedger):
        """Read a signed page from the authoritative ledger. No state mutations
        except consuming the request counter. Requests are session-bound."""
        if ledger.identity!=self.identity:
            raise AuthError("ledger identity mismatch")
        stamp=now_int(self.clock)
        row=self.db.execute("SELECT public,epoch,revoked,session,expires,counter FROM cs_body WHERE body=?",
                            (body,)).fetchone()
        if not row or row[2] or not row[3] or stamp>=row[4]:
            raise AuthError("session unavailable")
        obj=exact(verify(public_key(row[0]),request),
                  "type identity body session epoch counter after head limit nonce")
        if (obj["type"]!="continuity.pull" or obj["identity"]!=self.identity or obj["body"]!=body
                or obj["session"]!=row[3] or type(obj["epoch"]) is not int or obj["epoch"]!=row[1]
                or type(obj["counter"]) is not int or obj["counter"]!=row[5]+1
                or obj["counter"]>=2**53 or type(obj["after"]) is not int
                or not 0<=obj["after"]<=ledger.snapshot().sequence
                or type(obj["limit"]) is not int or not 1<=obj["limit"]<=MAX_BATCH):
            raise AuthError("invalid or replayed pull")
        ident(obj["nonce"])
        expected=ZERO if obj["after"]==0 else ledger.page(obj["after"]-1,1)[0].digest
        if obj["head"]!=expected:
            raise AuthError("history fork or rollback")
        events=ledger.page(obj["after"],obj["limit"])
        payload={"type":"continuity.batch","identity":self.identity,"body":body,
            "session":row[3],"epoch":row[1],"counter":obj["counter"],"nonce":obj["nonce"],
            "after":obj["after"],"previous":expected,
            "events":[e.wire(self.identity) for e in events],
            "head":events[-1].digest if events else expected,
            "expires":min(row[4],stamp+30)}
        packet=sign(self.root_key,payload)
        with self.db:
            result=self.db.execute("UPDATE cs_body SET counter=? WHERE body=? AND epoch=? "
                "AND session=? AND counter=? AND revoked=0",
                (obj["counter"],body,row[1],row[3],row[5]))
            if result.rowcount!=1:
                raise AuthError("session changed")
        return packet


class Replica:
    """Read-only historical metadata replica; independently pinned root.

    No Runtime or PlanJournal instance is constructed. Imported state cannot
    mint grants, execute tools or resume tasks. A separately stored trusted
    anchor can detect rollback of the replica database.
    """
    def __init__(self,path,identity,body,root,device_key,*,anchor=None,clock=lambda:int(time.time())):
        self.identity=ident(identity)
        self.body=ident(body)
        self.root=root
        self.root_key=public_key(root)
        self.device_key=device_key
        self.clock=clock
        self.session=None
        self.counter=0
        self.pending=None
        self.pending_challenge=None
        self.db=sqlite3.connect(path)
        try:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA synchronous=FULL")
            with self.db:
                self.db.execute("CREATE TABLE IF NOT EXISTS replica_pin(identity TEXT,body TEXT,root TEXT)")
                rows=self.db.execute("SELECT * FROM replica_pin").fetchall()
                if not rows:
                    self.db.execute("INSERT INTO replica_pin VALUES (?,?,?)",(identity,body,root))
                elif rows!=[(identity,body,root)]:
                    raise AuthError("replica pin mismatch")
                self.db.execute("CREATE TABLE IF NOT EXISTS replica_event(seq INTEGER PRIMARY KEY, wire TEXT NOT NULL)")
                self.db.execute("CREATE TABLE IF NOT EXISTS replica_session(epoch INTEGER NOT NULL)")
                if not self.db.execute("SELECT 1 FROM replica_session").fetchone():
                    self.db.execute("INSERT INTO replica_session VALUES (0)")
                self.db.execute("CREATE TABLE IF NOT EXISTS replica_page(first_seq INTEGER PRIMARY KEY, packet TEXT NOT NULL)")
            self.state,self.sequence,self.head,self.seen=empty_state(),0,ZERO,set()
            # Reconstruct only from retained root-signed pages; the row index
            # must exactly match their events. Expiry is checked on admission,
            # not on historical replay.
            for first,raw in self.db.execute("SELECT first_seq,packet FROM replica_page ORDER BY first_seq"):
                obj=exact(verify(self.root_key,parse_json(raw)),
                          "type identity body session epoch counter nonce after previous events head expires")
                if (first!=self.sequence+1 or obj["type"]!="continuity.batch"
                        or obj["identity"]!=self.identity or obj["body"]!=self.body
                        or obj["after"]!=self.sequence or obj["previous"]!=self.head
                        or type(obj["events"]) is not list or not 1<=len(obj["events"])<=MAX_BATCH):
                    raise AuthError("invalid historical signed page")
                for event in obj["events"]:
                    self._apply(event,self.state,self.seen,self.sequence,self.head)
                    row=self.db.execute("SELECT wire FROM replica_event WHERE seq=?",
                                        (event["sequence"],)).fetchone()
                    if row!=(canonical(event),):
                        raise AuthError("replica event index mismatch")
                    self.sequence,self.head=event["sequence"],event["digest"]
                if self.head!=obj["head"]:
                    raise AuthError("historical page head mismatch")
            if self.db.execute("SELECT COUNT(*) FROM replica_event").fetchone()[0]!=self.sequence:
                raise AuthError("unsigned or missing replica events")
            if anchor is not None:
                seq,h=anchor
                if type(seq) is not int or not 0<=seq<=self.sequence:
                    raise AuthError("replica rollback below trusted anchor")
                row=self.db.execute("SELECT wire FROM replica_event WHERE seq=?",(seq,)).fetchone()
                if (ZERO if seq==0 else parse_json(row[0])["digest"])!=h:
                    raise AuthError("replica anchor mismatch")
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def anchor(self):
        return self.sequence,self.head

    def proof(self,packet):
        challenge=exact(verify(self.root_key,packet),"type identity body nonce expires")
        stamp=now_int(self.clock)
        if (challenge["type"]!="body.challenge" or challenge["identity"]!=self.identity
                or challenge["body"]!=self.body or type(challenge["expires"]) is not int
                or not stamp<challenge["expires"]<=stamp+30):
            raise AuthError("invalid challenge")
        ident(challenge["nonce"])
        self.session=None
        self.pending=None
        self.pending_challenge=challenge["nonce"]
        return sign(self.device_key,{**challenge,"type":"body.proof"})

    def accept_session(self,packet):
        obj=exact(verify(self.root_key,packet),"type identity body session epoch expires challenge scope")
        stamp=now_int(self.clock)
        if (obj["type"]!="body.session" or obj["identity"]!=self.identity or obj["body"]!=self.body
                or obj["scope"]!="continuity.read" or self.pending_challenge is None
                or obj["challenge"]!=self.pending_challenge or type(obj["epoch"]) is not int
                or obj["epoch"]<=0 or type(obj["expires"]) is not int
                or not stamp<obj["expires"]<=stamp+300):
            raise AuthError("invalid read session")
        ident(obj["session"])
        with self.db:
            result=self.db.execute("UPDATE replica_session SET epoch=? WHERE epoch<?",
                                   (obj["epoch"],obj["epoch"]))
            if result.rowcount!=1:
                raise AuthError("stale session epoch")
        self.pending_challenge=None
        self.session=Session(obj["session"],self.body,obj["epoch"],obj["expires"])
        self.counter=0
        self.pending=None

    def request(self,limit=MAX_BATCH):
        if self.session is None or now_int(self.clock)>=self.session.expires or self.pending:
            raise AuthError("read session unavailable or request outstanding")
        if type(limit) is not int or not 1<=limit<=MAX_BATCH:
            raise AuthError("invalid page limit")
        obj={"type":"continuity.pull","identity":self.identity,"body":self.body,
             "session":self.session.id,"epoch":self.session.epoch,"counter":self.counter+1,
             "after":self.sequence,"head":self.head,"limit":limit,"nonce":token()}
        self.pending=obj
        return sign(self.device_key,obj)

    def _apply(self,obj,state,seen,seq,head):
        exact(obj,"version identity sequence event_id kind source parents payload previous timestamp_ns digest")
        if (type(obj["version"]) is not int or obj["version"]!=2
                or obj["identity"]!=self.identity or type(obj["sequence"]) is not int
                or obj["sequence"]!=seq+1 or seq>=MAX_EVENTS or obj["previous"]!=head
                or type(obj["timestamp_ns"]) is not int or not 0<=obj["timestamp_ns"]<2**63):
            raise AuthError("invalid replicated chain")
        ident(obj["event_id"])
        ident(obj["source"])
        parents=obj["parents"]
        if (type(parents) is not list or len(parents)>8
                or any(type(p) is not str or p not in seen for p in parents)
                or len(set(parents))!=len(parents) or obj["event_id"] in seen):
            raise AuthError("invalid replicated causality")
        raw=check_payload(obj["kind"],obj["payload"])
        if digest({k:v for k,v in obj.items() if k!="digest"})!=obj["digest"]:
            raise AuthError("replicated digest mismatch")
        event=StreamEvent(obj["sequence"],obj["event_id"],obj["kind"],obj["source"],
                          tuple(parents),raw,head,obj["timestamp_ns"],obj["digest"])
        reduce_state(state,event)
        seen.add(event.event_id)

    def accept(self,packet):
        import copy
        if self.session is None or self.pending is None:
            raise AuthError("no outstanding pull")
        obj=exact(verify(self.root_key,packet),
                  "type identity body session epoch counter nonce after previous events head expires")
        p=self.pending
        stamp=now_int(self.clock)
        if (obj["type"]!="continuity.batch" or any(obj[k]!=p[k] for k in
                ("identity","body","session","epoch","counter","nonce","after"))
                or obj["previous"]!=self.head or type(obj["expires"]) is not int
                or not stamp<obj["expires"]<=min(self.session.expires,stamp+30)
                or type(obj["events"]) is not list or len(obj["events"])>p["limit"]):
            raise AuthError("invalid or stale signed page")
        state,seen=copy.deepcopy(self.state),set(self.seen)
        seq,head=self.sequence,self.head
        rows=[]
        for event in obj["events"]:
            self._apply(event,state,seen,seq,head)
            seq,head=event["sequence"],event["digest"]
            rows.append((seq,canonical(event)))
        if head!=obj["head"]:
            raise AuthError("page head mismatch")
        with self.db:
            self.db.executemany("INSERT INTO replica_event VALUES (?,?)",rows)
            if rows:
                self.db.execute("INSERT INTO replica_page VALUES (?,?)",
                                (rows[0][0],canonical(packet)))
        self.state,self.seen,self.sequence,self.head=state,seen,seq,head
        self.counter=p["counter"]
        self.pending=None
        return self.anchor()

    def historical_state(self):
        return parse_json(canonical(self.state))
