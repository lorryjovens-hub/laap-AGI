import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from laap.agi.realtime_continuity import StreamLedger, ContinuityBridge, ContinuityError, digest
from laap.agi.realtime_gateway import parse_json
from laap.agi.realtime_sac_durable import PlanJournal, DurableExecution
from laap.agi.realtime_sac import Registry,Compiler
from laap.agi.realtime_fabric import Runtime
from laap.agi.realtime_desktop import Scratchpad,TEXT_CAP,MARK_CAP,surface_capability
from test_realtime_sac import ir,step,bind_pad


def memory(ref="m1"):
    return {"namespace":"episodic","ref":ref,"content_digest":digest({"example":ref})}


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=str(Path(self.tmp.name)/"continuity.sqlite")
        self.ledger=StreamLedger(self.path,"agent-1",clock_ns=lambda:10)

    def tearDown(self):
        self.ledger.close()
        self.tmp.cleanup()

    def test_chain_replay_and_identity(self):
        a=self.ledger.append("e1","memory.reference","memory",memory())
        b=self.ledger.append("e2","memory.reference","memory",memory("m2"),parents=("e1",))
        self.assertEqual(b.previous,a.digest)
        expected=self.ledger.snapshot()
        self.ledger.close()
        self.ledger=StreamLedger(self.path,"agent-1")
        self.assertEqual(self.ledger.verify(),expected)
        with self.assertRaises(ContinuityError):
            StreamLedger(self.path,"other")

    def test_duplicate_id_conflict_and_missing_parent(self):
        a=self.ledger.append("e1","memory.reference","memory",memory())
        self.assertEqual(self.ledger.append("e1","memory.reference","memory",memory()),a)
        with self.assertRaises(ContinuityError):
            self.ledger.append("e1","memory.reference","memory",memory("other"))
        with self.assertRaises(ContinuityError):
            self.ledger.append("e2","memory.reference","memory",memory(),parents=("missing",))
        self.assertEqual(self.ledger.snapshot().sequence,1)

    def test_tampering_detected(self):
        self.ledger.append("e1","memory.reference","memory",memory())
        with self.ledger.db:
            self.ledger.db.execute("UPDATE cs_event SET payload=? WHERE sequence=1",
                                   ('{"forged":true}',))
        with self.assertRaises(ContinuityError):
            self.ledger.verify()

    def test_body_epoch_sequence_fence(self):
        p={"body":"desk","epoch":1,"sequence":2,"state_digest":digest("redacted")}
        self.ledger.append("e1","body.observation","host",p)
        with self.assertRaises(ContinuityError):
            self.ledger.append("e2","body.observation","host",dict(p,sequence=1))
        self.ledger.append("e3","body.observation","host",dict(p,epoch=2,sequence=0))
        self.assertEqual(self.ledger.snapshot().sequence,2)

    def test_no_authority_or_raw_payload(self):
        for p in (dict(memory(),grant=True),dict(memory(),raw="secret")):
            with self.assertRaises(ContinuityError):
                self.ledger.append("bad","memory.reference","memory",p)
        self.assertEqual(self.ledger.snapshot().sequence,0)

    def test_projection_bounded_and_replay_stable(self):
        for i in range(140):
            self.ledger.append("e"+str(i),"memory.reference","memory",memory("m"+str(i)))
        state=parse_json(self.ledger.snapshot().state_json)
        self.assertEqual(len(state["memory_refs"]),128)
        self.assertNotIn("8:episodic:m0",state["memory_refs"])
        self.assertEqual(self.ledger.verify(),self.ledger.snapshot())
        self.assertEqual(len(self.ledger.page(130,20)),10)

    def test_memory_reference_namespace_collision(self):
        for eid,ns,ref in (("e1","a:b","c"),("e2","a","b:c")):
            self.ledger.append(eid,"memory.reference","memory",
                {"namespace":ns,"ref":ref,"content_digest":digest(ref)})
        self.assertEqual(len(parse_json(self.ledger.snapshot().state_json)["memory_refs"]),2)

    def test_body_limit_keeps_high_water(self):
        for i in range(64):
            self.ledger.append("body"+str(i),"body.observation","host",
                {"body":"b"+str(i),"epoch":1,"sequence":10,"state_digest":digest(i)})
        for body,seq in (("new",1),("b0",9)):
            with self.assertRaises(ContinuityError):
                self.ledger.append("bad","body.observation","host",
                    {"body":body,"epoch":1,"sequence":seq,"state_digest":digest(seq)})

    def test_concurrent_writer_fenced(self):
        second=StreamLedger(self.path,"agent-1")
        try:
            self.ledger.append("e1","memory.reference","memory",memory())
            with self.assertRaises(ContinuityError):
                second.append("e2","memory.reference","memory",memory())
        finally:
            second.close()


class BridgeTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_plan_checkpoint_and_receipt(self):
        ledger=StreamLedger(":memory:","agent-1")
        journal=PlanJournal(":memory:")
        try:
            rt=Runtime(journal)
            pad=Scratchpad()
            rt.register_body("desk")
            for cap in (TEXT_CAP,MARK_CAP):
                rt.register("desk",cap,surface_capability(pad,cap))
            r=Registry()
            bind_pad(r,pad)
            r.seal()
            run=DurableExecution(Compiler(r),rt,ir(step()))
            bridge=ContinuityBridge(ledger,journal)
            initial=bridge.checkpoint(run.run_id)
            result=await run.approve(run.prepare().token)
            receipt=bridge.receipt(result.action_id,parents=(initial.event_id,))
            final=bridge.checkpoint(run.run_id,parents=(receipt.event_id,))
            self.assertEqual(bridge.checkpoint(run.run_id,parents=(receipt.event_id,)),final)
            state=parse_json(ledger.verify().state_json)
            self.assertEqual(state["tasks"][run.run_id]["state"],"completed")
            self.assertEqual(state["receipts"][result.action_id]["status"],"verified")
            self.assertEqual(rt.grants,{})
        finally:
            journal.close()
            ledger.close()

    async def test_cognitive_bus_snapshot_redaction(self):
        ledger=StreamLedger(":memory:","agent-1")
        journal=PlanJournal(":memory:")
        try:
            from laap.agi.cognitive_bus import CognitiveBus
            bus=CognitiveBus(agent_name="test")
            bus.set_needs(competence=.4)
            bridge=ContinuityBridge(ledger,journal)
            bridge.cognition("cog1",bus)
            state=parse_json(ledger.snapshot().state_json)["cognition"]
            self.assertEqual(state["needs"]["competence"],.4)
            self.assertNotIn("narrative",state)
            self.assertNotIn("salience_map",state["attention"])
        finally:
            journal.close()
            ledger.close()


    async def test_recurring_checkpoint_state_is_not_deduplicated(self):
        ledger=StreamLedger(":memory:","agent-1")
        journal=PlanJournal(":memory:")
        try:
            rt=Runtime(journal)
            pad=Scratchpad()
            rt.register_body("desk")
            for cap in (TEXT_CAP,MARK_CAP):
                rt.register("desk",cap,surface_capability(pad,cap))
            r=Registry()
            bind_pad(r,pad)
            r.seal()
            compiler=Compiler(r)
            run=DurableExecution(compiler,rt,ir(step()))
            bridge=ContinuityBridge(ledger,journal)
            first=bridge.checkpoint(run.run_id)
            run.interrupt()
            bridge.checkpoint(run.run_id)
            rt.resume("desk")
            resumed=DurableExecution(compiler,rt,ir(step()),resume_id=run.run_id)
            third=bridge.checkpoint(resumed.run_id)
            self.assertNotEqual(first.event_id,third.event_id)
            self.assertEqual(third.sequence,3)
            self.assertEqual(parse_json(ledger.verify().state_json)["tasks"][run.run_id]["state"],"active")
        finally:
            journal.close()
            ledger.close()
