"""V7.3a continuity ledger: historical cognitive state, not control authority.

CognitiveBus remains the live cognitive state owner; PlanJournal remains the
action/plan authority. One trusted writer and one identity per database.
Hash chaining detects accidental corruption, not a malicious database owner.
"""
from __future__ import annotations

import hashlib
import math
import sqlite3
import time
from dataclasses import dataclass
from typing import Callable

from laap.agi.realtime_gateway import parse_json
from laap.agi.realtime_sac import canonical, ident
from laap.agi.realtime_sac_durable import PlanJournal


ZERO = "0" * 64
MAX_EVENTS = 100000
KINDS = {"cognitive.snapshot", "memory.reference", "task.checkpoint",
         "action.receipt", "body.observation"}


class ContinuityError(ValueError):
    pass


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def number(value):
    if type(value) not in (int,float) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ContinuityError("invalid cognitive scalar")
    return float(value)


def hash_id(value):
    if type(value) is not str or len(value)!=64 or any(c not in "0123456789abcdef" for c in value):
        raise ContinuityError("invalid digest")
    return value


def check_payload(kind, obj):
    """Strict bounded metadata; no raw media, prompts, credentials or grants."""
    if type(obj) is not dict:
        raise ContinuityError("invalid event payload")
    expected = {
        "cognitive.snapshot": {"needs","emotion","attention","self_presence","curiosity"},
        "memory.reference": {"namespace","ref","content_digest"},
        "task.checkpoint": {"run_id","plan_digest","state","steps"},
        "action.receipt": {"action_id","body","capability","status"},
        "body.observation": {"body","epoch","sequence","state_digest"},
    }
    if kind not in KINDS or set(obj)!=expected[kind]:
        raise ContinuityError("invalid event schema")
    if kind=="cognitive.snapshot":
        if type(obj["needs"]) is not dict or set(obj["needs"])!={"competence","autonomy","relatedness","certainty","growth"}:
            raise ContinuityError("invalid need state")
        for value in obj["needs"].values():
            number(value)
        e,a=obj["emotion"],obj["attention"]
        if type(e) is not dict or set(e)!={"valence","arousal","dominance"}:
            raise ContinuityError("invalid emotion state")
        if type(a) is not dict or set(a)!={"focus","intensity"}:
            raise ContinuityError("invalid attention state")
        if e["valence"] not in ("positive_high","positive_mild","neutral","negative_mild",
                                "negative_high","stressed","curious","confused"):
            raise ContinuityError("invalid valence")
        if a["focus"] not in ("user","task","self","environment","memory","planning","learning","idle"):
            raise ContinuityError("invalid attention")
        for value in (e["arousal"],e["dominance"],a["intensity"],obj["self_presence"],obj["curiosity"]):
            number(value)
    elif kind=="memory.reference":
        ident(obj["namespace"])
        ident(obj["ref"])
        hash_id(obj["content_digest"])
    elif kind=="task.checkpoint":
        ident(obj["run_id"])
        hash_id(obj["plan_digest"])
        if obj["state"] not in ("ready","active","suspended","completed"):
            raise ContinuityError("invalid task state")
        if type(obj["steps"]) is not list or not 0<len(obj["steps"])<=32:
            raise ContinuityError("invalid task steps")
        seen=set()
        for row in obj["steps"]:
            if type(row) is not list or len(row)!=3:
                raise ContinuityError("invalid step")
            sid,state,action=row
            ident(sid)
            if sid in seen or state not in ("waiting","reserved","verified","unknown","reconcile","attested"):
                raise ContinuityError("invalid step state")
            seen.add(sid)
            if action is not None:
                ident(action)
            if (state=="waiting") != (action is None):
                raise ContinuityError("invalid step action link")
    elif kind=="action.receipt":
        for key in ("action_id","body","capability"):
            ident(obj[key])
        if obj["status"] not in ("pending","verified","unknown","reconciled"):
            raise ContinuityError("invalid receipt state")
    else:
        ident(obj["body"])
        for key in ("epoch","sequence"):
            if type(obj[key]) is not int or not 0<=obj[key]<2**63:
                raise ContinuityError("invalid observation metadata")
        hash_id(obj["state_digest"])
    raw=canonical(obj)
    if len(raw.encode("utf-8"))>16384:
        raise ContinuityError("payload too large")
    return raw


@dataclass(frozen=True, slots=True)
class StreamEvent:
    sequence: int
    event_id: str
    kind: str
    source: str
    parents: tuple[str,...]
    payload_json: str
    previous: str
    timestamp_ns: int
    digest: str

    def envelope(self, identity):
        return {"version":2,"identity":identity,"sequence":self.sequence,
                "event_id":self.event_id,"kind":self.kind,"source":self.source,
                "parents":list(self.parents),"payload":parse_json(self.payload_json),
                "previous":self.previous,"timestamp_ns":self.timestamp_ns}

    def wire(self, identity):
        return {**self.envelope(identity),"digest":self.digest}


@dataclass(frozen=True, slots=True)
class Snapshot:
    identity: str
    sequence: int
    head: str
    state_json: str
    digest: str


def reduce_state(state, event):
    """Bounded projection of historical metadata, never a restored grant."""
    obj=parse_json(event.payload_json)
    kind=event.kind
    if kind=="cognitive.snapshot":
        state["cognition"]=obj
    elif kind=="memory.reference":
        # Length-prefixed namespace avoids delimiter collisions.
        key=str(len(obj["namespace"]))+":"+obj["namespace"]+":"+obj["ref"]
        state["memory_refs"].pop(key,None)
        state["memory_refs"][key]=obj
        while len(state["memory_refs"])>128:
            state["memory_refs"].pop(next(iter(state["memory_refs"])))
    elif kind=="task.checkpoint":
        key=obj["run_id"]
        state["tasks"].pop(key,None)
        state["tasks"][key]=obj
        while len(state["tasks"])>64:
            state["tasks"].pop(next(iter(state["tasks"])))
    elif kind=="action.receipt":
        key=obj["action_id"]
        state["receipts"].pop(key,None)
        state["receipts"][key]=obj
        while len(state["receipts"])>128:
            state["receipts"].pop(next(iter(state["receipts"])))
    else:
        key=obj["body"]
        previous=state["bodies"].get(key)
        if previous is None and len(state["bodies"])>=64:
            raise ContinuityError("body registration limit reached")
        if previous and (obj["epoch"],obj["sequence"]) <= (previous["epoch"],previous["sequence"]):
            raise ContinuityError("body observation regressed")
        state["bodies"].pop(key,None)
        state["bodies"][key]=obj
        # Do not evict body high-water marks: otherwise old observations
        # could re-enter after eviction.


def empty_state():
    return {"cognition":None,"memory_refs":{},"tasks":{},"receipts":{},"bodies":{}}


class StreamLedger:
    def __init__(self,path,identity,*,clock_ns:Callable[[],int]=time.time_ns):
        self.identity=ident(identity)
        self.clock_ns=clock_ns
        self.db=sqlite3.connect(path)
        try:
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA synchronous=FULL")
            with self.db:
                self.db.execute("CREATE TABLE IF NOT EXISTS cs_identity (id TEXT PRIMARY KEY)")
                row=self.db.execute("SELECT id FROM cs_identity").fetchall()
                if not row:
                    self.db.execute("INSERT INTO cs_identity VALUES (?)",(self.identity,))
                elif row!=[(self.identity,)]:
                    raise ContinuityError("identity mismatch")
                self.db.execute("""CREATE TABLE IF NOT EXISTS cs_event (
                    sequence INTEGER PRIMARY KEY, event_id TEXT UNIQUE NOT NULL,
                    kind TEXT NOT NULL, source TEXT NOT NULL, parents TEXT NOT NULL,
                    payload TEXT NOT NULL, previous TEXT NOT NULL,
                    stamp INTEGER NOT NULL, digest TEXT UNIQUE NOT NULL
                )""")
            self._state,self._sequence,self._head=self._replay()
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def _row(self,row):
        seq,eid,kind,source,parents,payload,previous,stamp,h=row
        p=parse_json(parents)
        if type(p) is not list or len(p)>8:
            raise ContinuityError("invalid causal parents")
        if canonical(p)!=parents or any(type(x) is not str for x in p):
            raise ContinuityError("noncanonical causal parents")
        return StreamEvent(seq,eid,kind,source,tuple(p),payload,previous,stamp,h)

    def _replay(self):
        state=empty_state()
        seq,head=0,ZERO
        seen=set()
        for row in self.db.execute("SELECT * FROM cs_event ORDER BY sequence"):
            e=self._row(row)
            if seq>=MAX_EVENTS or e.sequence!=seq+1 or e.previous!=head:
                raise ContinuityError("broken event chain")
            ident(e.event_id)
            ident(e.source)
            if (len(set(e.parents))!=len(e.parents) or any(p not in seen for p in e.parents)
                    or e.event_id in seen or type(e.timestamp_ns) is not int or e.timestamp_ns<0):
                raise ContinuityError("invalid event causality")
            if check_payload(e.kind,parse_json(e.payload_json))!=e.payload_json:
                raise ContinuityError("noncanonical payload")
            if digest(e.envelope(self.identity))!=e.digest:
                raise ContinuityError("event digest mismatch")
            reduce_state(state,e)
            seq,head=e.sequence,e.digest
            seen.add(e.event_id)
        return state,seq,head

    def append(self,event_id,kind,source,payload,*,parents=()):
        ident(event_id)
        ident(source)
        if type(parents) is not tuple or len(parents)>8 or len(set(parents))!=len(parents):
            raise ContinuityError("invalid causal parents")
        for p in parents:
            ident(p)
        raw=check_payload(kind,payload)
        existing=self.db.execute("SELECT * FROM cs_event WHERE event_id=?",(event_id,)).fetchone()
        if existing:
            e=self._row(existing)
            if digest(e.envelope(self.identity))!=e.digest:
                raise ContinuityError("existing event digest mismatch")
            if (e.kind,e.source,e.parents,e.payload_json)!=(kind,source,parents,raw):
                raise ContinuityError("event ID reused with different content")
            return e
        if self._sequence>=MAX_EVENTS:
            raise ContinuityError("ledger retention limit reached")
        for p in parents:
            if not self.db.execute("SELECT 1 FROM cs_event WHERE event_id=?",(p,)).fetchone():
                raise ContinuityError("missing causal parent")
        stamp=self.clock_ns()
        if type(stamp) is not int or not 0<=stamp<2**63:
            raise ContinuityError("invalid event timestamp")
        e=StreamEvent(self._sequence+1,event_id,kind,source,parents,raw,self._head,stamp,"")
        e=StreamEvent(e.sequence,e.event_id,e.kind,e.source,e.parents,e.payload_json,
                      e.previous,e.timestamp_ns,digest(e.envelope(self.identity)))
        # Preserve insertion order in projection for deterministic eviction.
        import copy
        next_state=copy.deepcopy(self._state)
        reduce_state(next_state,e)
        with self.db:
            row=self.db.execute("SELECT sequence,digest FROM cs_event ORDER BY sequence DESC LIMIT 1").fetchone()
            if (row or (0,ZERO))!=(self._sequence,self._head):
                raise ContinuityError("concurrent ledger writer")
            self.db.execute("INSERT INTO cs_event VALUES (?,?,?,?,?,?,?,?,?)",
                (e.sequence,e.event_id,e.kind,e.source,canonical(list(e.parents)),raw,
                 e.previous,e.timestamp_ns,e.digest))
        self._state,self._sequence,self._head=next_state,e.sequence,e.digest
        return e

    def snapshot(self):
        raw=canonical(self._state)
        h=digest({"identity":self.identity,"sequence":self._sequence,
                  "head":self._head,"state":parse_json(raw)})
        return Snapshot(self.identity,self._sequence,self._head,raw,h)

    def verify(self):
        state,seq,head=self._replay()
        if (canonical(state),seq,head)!=(canonical(self._state),self._sequence,self._head):
            raise ContinuityError("live projection differs from ledger")
        return self.snapshot()

    def page(self,after=0,limit=128):
        if type(after) is not int or not 0<=after<=self._sequence or type(limit) is not int or not 1<=limit<=256:
            raise ContinuityError("invalid event cursor")
        return tuple(self._row(r) for r in self.db.execute(
            "SELECT * FROM cs_event WHERE sequence>? ORDER BY sequence LIMIT ?",(after,limit)))


def cognitive_snapshot(bus):
    """Existing CognitiveBus stays authoritative; discard free-text fields."""
    state=bus.snapshot().to_dict()
    e,a=state["emotion"],state["attention"]
    return {"needs":state["needs"],"emotion":{k:e[k] for k in ("valence","arousal","dominance")},
            "attention":{k:a[k] for k in ("focus","intensity")},
            "self_presence":state["self_presence"],"curiosity":state["curiosity"]}


class ContinuityBridge:
    """Trusted pull bridge; no new authority and no raw model output."""
    def __init__(self,ledger:StreamLedger,plans:PlanJournal):
        self.ledger,self.plans=ledger,plans

    def checkpoint(self,run_id,*,parents=()):
        cp=self.plans.checkpoint(run_id)
        obj={"run_id":cp.run_id,"plan_digest":cp.digest,"state":cp.state,
             "steps":[list(row) for row in cp.steps]}
        # Identical content can recur after suspension/resume. Include the
        # prior event for this run, not merely the content, in its identity.
        return self._pull("task.checkpoint","sac","run_id",run_id,obj,parents)

    def receipt(self,action_id,*,parents=()):
        row=self.plans.db.execute("SELECT body,capability,status FROM action_journal WHERE id=?",
                                  (action_id,)).fetchone()
        if row is None:
            raise ContinuityError("unknown action receipt")
        obj={"action_id":action_id,"body":row[0],"capability":row[1],"status":row[2]}
        return self._pull("action.receipt","runtime","action_id",action_id,obj,parents)

    def _pull(self,kind,source,key,value,obj,parents):
        row=self.ledger.db.execute("SELECT * FROM cs_event WHERE kind=? "
            "AND json_extract(payload,?)=? ORDER BY sequence DESC LIMIT 1",
            (kind,"$."+key,value)).fetchone()
        prior=self.ledger._row(row) if row else None
        if prior and prior.payload_json==canonical(obj):
            # Idempotent only for consecutive equal authoritative state.
            if prior.parents!=parents:
                raise ContinuityError("existing pull has different causal parents")
            return self.ledger.append(prior.event_id,kind,source,obj,parents=parents)
        eid=source+":"+digest({"payload":obj,"prior":prior.digest if prior else ZERO})
        return self.ledger.append(eid,kind,source,obj,parents=parents)

    def cognition(self,event_id,bus,*,parents=()):
        return self.ledger.append(event_id,"cognitive.snapshot","cognitive_bus",
                                  cognitive_snapshot(bus),parents=parents)
