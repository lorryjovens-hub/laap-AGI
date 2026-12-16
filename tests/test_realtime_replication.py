import tempfile
import unittest
from pathlib import Path
from laap.agi.realtime_continuity import StreamLedger,digest
from laap.agi.realtime_replication import Authority,Replica,AuthError,export_public,sign,verify


class ReplicationTests(unittest.TestCase):
    def setUp(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        self.key=Ed25519PrivateKey.generate()
        self.device=Ed25519PrivateKey.generate()
        self.root=export_public(self.key.public_key())
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)
        self.now=[1000]
        self.clock=lambda:self.now[0]
        self.a=Authority(str(self.path/"auth"),"agent",self.key,clock=self.clock)
        self.a.enroll("desk",export_public(self.device.public_key()))
        self.l=StreamLedger(":memory:","agent")
        self.r=Replica(str(self.path/"replica"),"agent","desk",self.root,self.device,clock=self.clock)
        self.l.append("a","memory.reference","memory",
            {"namespace":"episodic","ref":"a","content_digest":digest("a")})
        self.l.append("b","memory.reference","memory",
            {"namespace":"episodic","ref":"b","content_digest":digest("b")},parents=("a",))

    def tearDown(self):
        self.r.close()
        self.l.close()
        self.a.close()
        self.tmp.cleanup()

    def connect(self):
        proof=self.r.proof(self.a.challenge("desk"))
        ticket=self.a.open("desk",proof)
        self.r.accept_session(ticket)
        return proof,ticket

    def test_signed_pages_and_restart(self):
        self.connect()
        for _ in range(2):
            self.r.accept(self.a.batch("desk",self.r.request(1),self.l))
        anchor=self.r.anchor()
        self.assertEqual(anchor,(2,self.l.snapshot().head))
        self.assertEqual(self.r.historical_state()["memory_refs"],
                         __import__("json").loads(self.l.snapshot().state_json)["memory_refs"])
        self.r.close()
        self.r=Replica(str(self.path/"replica"),"agent","desk",self.root,self.device,
                       clock=self.clock,anchor=anchor)
        self.assertEqual(self.r.anchor(),anchor)
        self.assertIsNone(self.r.session)

    def test_challenge_and_pull_replay(self):
        proof,_=self.connect()
        with self.assertRaises(AuthError):
            self.a.open("desk",proof)
        request=self.r.request()
        packet=self.a.batch("desk",request,self.l)
        with self.assertRaises(AuthError):
            self.a.batch("desk",request,self.l)
        self.r.accept(packet)
        with self.assertRaises(AuthError):
            self.r.accept(packet)

    def test_forged_and_expired_page(self):
        self.connect()
        packet=self.a.batch("desk",self.r.request(),self.l)
        wrong=sign(self.device,verify(self.key.public_key(),packet))
        with self.assertRaises(AuthError):
            self.r.accept(wrong)
        self.assertEqual(self.r.anchor()[0],0)
        self.now[0]+=31
        with self.assertRaises(AuthError):
            self.r.accept(packet)

    def test_revocation_and_session_replacement(self):
        self.connect()
        request=self.r.request()
        self.connect()
        with self.assertRaises(AuthError):
            self.a.batch("desk",request,self.l)
        self.a.revoke("desk")
        with self.assertRaises(AuthError):
            self.a.batch("desk",self.r.request(),self.l)
        with self.assertRaises(AuthError):
            self.a.challenge("desk")

    def test_authority_restart_invalidates_session(self):
        self.connect()
        request=self.r.request()
        self.a.close()
        self.a=Authority(str(self.path/"auth"),"agent",self.key,clock=self.clock)
        with self.assertRaises(AuthError):
            self.a.batch("desk",request,self.l)

    def test_signed_malformed_batch_is_atomic(self):
        self.connect()
        packet=self.a.batch("desk",self.r.request(),self.l)
        obj=verify(self.key.public_key(),packet)
        obj["events"][1]["previous"]="0"*64
        with self.assertRaises(AuthError):
            self.r.accept(sign(self.key,obj))
        self.assertEqual(self.r.anchor()[0],0)
        self.assertEqual(self.r.db.execute("SELECT COUNT(*) FROM replica_event").fetchone()[0],0)
        self.r.accept(packet)

    def test_external_anchor_detects_rollback(self):
        self.connect()
        self.r.accept(self.a.batch("desk",self.r.request(),self.l))
        anchor=self.r.anchor()
        with self.r.db:
            self.r.db.execute("DELETE FROM replica_event WHERE seq=2")
        with self.assertRaises(AuthError):
            Replica(str(self.path/"replica"),"agent","desk",self.root,self.device,
                    clock=self.clock,anchor=anchor)

    def test_device_key_mismatch(self):
        challenge=verify(self.key.public_key(),self.a.challenge("desk"))
        with self.assertRaises(AuthError):
            self.a.open("desk",sign(self.key,{**challenge,"type":"body.proof"}))

    def test_wrong_history_head(self):
        self.connect()
        request=self.r.request()
        obj=verify(self.device.public_key(),request)
        obj["head"]="f"*64
        with self.assertRaises(AuthError):
            self.a.batch("desk",sign(self.device,obj),self.l)


    def test_signed_challenge_and_bound_ticket(self):
        challenge=self.a.challenge("desk")
        obj=verify(self.key.public_key(),challenge)
        with self.assertRaises(AuthError):
            self.r.proof(sign(self.device,obj))
        proof=self.r.proof(challenge)
        first=self.a.open("desk",proof)
        self.r.accept_session(first)
        self.r.proof(self.a.challenge("desk"))
        with self.assertRaises(AuthError):
            self.r.accept_session(first)

    def test_historical_signature_revalidated_on_restart(self):
        self.connect()
        self.r.accept(self.a.batch("desk",self.r.request(),self.l))
        row=self.r.db.execute("SELECT packet FROM replica_page").fetchone()[0]
        from laap.agi.realtime_gateway import parse_json
        from laap.agi.realtime_sac import canonical
        original=parse_json(row)
        forged=sign(self.device,verify(self.key.public_key(),original))
        with self.r.db:
            self.r.db.execute("UPDATE replica_page SET packet=?",(canonical(forged),))
        with self.assertRaises(AuthError):
            Replica(str(self.path/"replica"),"agent","desk",self.root,self.device,clock=self.clock)

    def test_expired_history_remains_readable(self):
        self.connect()
        self.r.accept(self.a.batch("desk",self.r.request(),self.l))
        expected=self.r.anchor()
        self.now[0]+=1000
        self.r.close()
        self.r=Replica(str(self.path/"replica"),"agent","desk",self.root,self.device,clock=self.clock)
        self.assertEqual(self.r.anchor(),expected)
        self.assertIsNone(self.r.session)
