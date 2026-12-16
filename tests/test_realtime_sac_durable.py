import asyncio
import tempfile
import unittest
from pathlib import Path

from laap.agi.realtime_sac import Registry, Compiler
from laap.agi.realtime_sac_durable import PlanJournal, DurableExecution, PlanError
from laap.agi.realtime_fabric import Runtime, Action, Capability
from laap.agi.realtime_desktop import Scratchpad,TEXT_CAP,MARK_CAP,surface_capability
from test_realtime_sac import ir,step,bind_pad


class DurableTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=str(Path(self.tmp.name)/"state.sqlite")
        self.pad=Scratchpad()
        self.open()

    def open(self):
        self.j=PlanJournal(self.path)
        self.rt=Runtime(self.j)
        self.rt.register_body("desk")
        for cap in (TEXT_CAP,MARK_CAP):
            self.rt.register("desk",cap,surface_capability(self.pad,cap))
        r=Registry()
        bind_pad(r,self.pad)
        r.seal()
        self.c=Compiler(r)

    def restart(self):
        self.j.close()
        self.open()

    async def asyncTearDown(self):
        self.j.close()
        self.tmp.cleanup()

    def plan(self):
        return ir(step("a"),step("b",op="mark",value=True,deps=("a",)))

    async def test_verified_prefix_resume_without_replay(self):
        run=DurableExecution(self.c,self.rt,self.plan())
        first=await run.approve(run.prepare().token)
        self.assertEqual(first.status,"verified")
        cp=self.j.checkpoint(run.run_id)
        self.assertEqual(cp.steps[0],("a","verified",first.action_id))
        old=run.prepare()
        self.restart()
        self.assertEqual(self.j.checkpoint(run.run_id).state,"suspended")
        resumed=DurableExecution(self.c,self.rt,self.plan(),resume_id=run.run_id,verify_prefix=lambda cp,steps: True)
        self.assertEqual(resumed.prepare().step.id,"b")
        self.assertEqual((await resumed.approve(old.token)).status,"denied")
        self.assertEqual((await resumed.approve(resumed.prepare().token)).status,"verified")
        self.assertEqual(self.j.checkpoint(run.run_id).state,"completed")
        self.assertTrue(self.pad.snapshot().marked)

    async def test_crash_after_reservation_requires_reconciliation(self):
        run=DurableExecution(self.c,self.rt,self.plan())
        review=run.prepare()
        frame=self.rt.observe("desk",1,review.version)
        action=Action.from_frame(frame,TEXT_CAP,{"value":"hello","version":review.version})
        self.assertTrue(self.j.reserve_linked(action,run.run_id,0,incarnation=run.incarnation))
        self.restart()
        cp=self.j.checkpoint(run.run_id)
        self.assertEqual(cp.steps[0],("a","unknown",action.id))
        self.assertIn("desk",self.rt.paused)
        self.rt.reconcile("desk",action.id,"inspection:1","effect_observed")
        self.rt.resume("desk")
        with self.assertRaises(PlanError):
            DurableExecution(self.c,self.rt,self.plan(),resume_id=run.run_id,verify_prefix=lambda cp,steps: True)
        self.pad.set_user_value(TEXT_CAP,"hello")
        self.j.attest(run.run_id,"a","postcondition:1")
        resumed=DurableExecution(self.c,self.rt,self.plan(),resume_id=run.run_id,verify_prefix=lambda cp,steps: True)
        self.assertEqual(resumed.prepare().step.id,"b")
        self.assertEqual((await resumed.approve(resumed.prepare().token)).status,"verified")

    async def test_no_effect_reconciliation_never_replays(self):
        run=DurableExecution(self.c,self.rt,self.plan())
        review=run.prepare()
        frame=self.rt.observe("desk",1,review.version)
        action=Action.from_frame(frame,TEXT_CAP,{"value":"hello","version":review.version})
        self.j.reserve_linked(action,run.run_id,0,incarnation=run.incarnation)
        self.restart()
        self.rt.reconcile("desk",action.id,"inspection:2","no_effect_observed")
        self.rt.resume("desk")
        with self.assertRaises(PlanError):
            self.j.attest(run.run_id,"a","not sufficient")
        with self.assertRaises(PlanError):
            DurableExecution(self.c,self.rt,self.plan(),resume_id=run.run_id,verify_prefix=lambda cp,steps: True)

    async def test_changed_ir_and_completed_run_rejected(self):
        run=DurableExecution(self.c,self.rt,self.plan())
        await run.approve(run.prepare().token)
        self.restart()
        with self.assertRaises(PlanError):
            DurableExecution(self.c,self.rt,ir(step(value="different")),resume_id=run.run_id,verify_prefix=lambda cp,steps: True)
        resumed=DurableExecution(self.c,self.rt,self.plan(),resume_id=run.run_id,verify_prefix=lambda cp,steps: True)
        await resumed.approve(resumed.prepare().token)
        with self.assertRaises(PlanError):
            DurableExecution(self.c,self.rt,self.plan(),resume_id=run.run_id,verify_prefix=lambda cp,steps: True)

    async def test_atomic_reservation_rollback(self):
        run=DurableExecution(self.c,self.rt,self.plan())
        review=run.prepare()
        frame=self.rt.observe("desk",1,review.version)
        action=Action.from_frame(frame,TEXT_CAP,{"value":"hello","version":review.version})
        self.j.db.execute("""CREATE TRIGGER inject_failure BEFORE UPDATE ON sac_step
            WHEN NEW.state='reserved' BEGIN SELECT RAISE(ABORT,'injected'); END""")
        self.j.db.commit()
        with self.assertRaises(Exception):
            self.j.reserve_linked(action,run.run_id,0,incarnation=run.incarnation)
        self.assertIsNone(self.j.lookup(action.id))
        self.assertEqual(self.j.checkpoint(run.run_id).steps[0][1],"waiting")

    async def test_unknown_verification_is_durable(self):
        cap=self.rt.adapters["desk",TEXT_CAP]
        async def fail(p):
            return False
        self.rt.adapters["desk",TEXT_CAP]=Capability(cap.validate,cap.execute,fail,cap.current_version)
        run=DurableExecution(self.c,self.rt,self.plan())
        feedback=await run.approve(run.prepare().token)
        self.assertEqual(feedback.status,"unknown")
        cp=self.j.checkpoint(run.run_id)
        self.assertEqual(cp.state,"suspended")
        self.assertEqual(cp.steps[0][1],"unknown")
        self.assertEqual(cp.steps[1][1],"waiting")

    async def test_interrupt_without_effect_suspends(self):
        run=DurableExecution(self.c,self.rt,self.plan())
        run.prepare()
        run.interrupt()
        self.assertEqual(self.j.checkpoint(run.run_id).state,"suspended")
        self.rt.resume("desk")
        resumed=DurableExecution(self.c,self.rt,self.plan(),resume_id=run.run_id,verify_prefix=lambda cp,steps: True)
        self.assertEqual(resumed.prepare().step.id,"a")


    async def test_resume_requires_explicit_prefix_check(self):
        run=DurableExecution(self.c,self.rt,self.plan())
        await run.approve(run.prepare().token)
        self.restart()
        self.pad.set_user_value(TEXT_CAP,"changed")
        with self.assertRaises(PlanError):
            DurableExecution(self.c,self.rt,self.plan(),resume_id=run.run_id)
        with self.assertRaises(PlanError):
            DurableExecution(self.c,self.rt,self.plan(),resume_id=run.run_id,
                verify_prefix=lambda cp,steps:self.pad.snapshot().text=="hello")
        self.assertEqual(self.j.checkpoint(run.run_id).state,"suspended")

    async def test_old_instance_cannot_stop_new_incarnation(self):
        run=DurableExecution(self.c,self.rt,self.plan())
        run.interrupt()
        self.rt.resume("desk")
        resumed=DurableExecution(self.c,self.rt,self.plan(),resume_id=run.run_id)
        self.assertGreater(resumed.incarnation,run.incarnation)
        run.interrupt()
        self.assertFalse(self.rt.paused)
        self.assertEqual(self.j.checkpoint(run.run_id).state,"active")
        self.assertEqual((await resumed.approve(resumed.prepare().token)).status,"verified")
