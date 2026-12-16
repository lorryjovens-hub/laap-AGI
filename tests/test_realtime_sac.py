import asyncio
import json
import unittest

from laap.agi.realtime_sac import Registry, Binding, Compiler, Execution, CompileError
from laap.agi.realtime_fabric import Journal, Runtime, Capability
from laap.agi.realtime_desktop import Scratchpad, TEXT_CAP, MARK_CAP, surface_capability, validate_value


def ir(*steps):
    return json.dumps({"version":1,"steps":steps})


def step(sid="a", target="pad", op="text", value="hello", deps=()):
    return {"id":sid,"target":target,"operation":op,"arguments":{"value":value},
            "depends_on":list(deps)}


def bind_pad(registry, surface, body="desk", target="pad"):
    for op, cap in (("text",TEXT_CAP),("mark",MARK_CAP)):
        registry.register(Binding(target,op,body,cap,"gui",
            lambda p, c=cap: set(p)=={"value"} and validate_value(c,p["value"]),
            lambda s=surface:s.snapshot().version,
            lambda p,v: {"value":p["value"],"version":v}))


class CompilerTests(unittest.TestCase):
    def setUp(self):
        self.registry=Registry()
        bind_pad(self.registry,Scratchpad())
        self.registry.seal()
        self.c=Compiler(self.registry)

    def test_deterministic_dag_and_digest(self):
        a,b,c=step("a"),step("b",op="mark",value=True,deps=("a",)),step("c",deps=("a",))
        p=self.c.compile(ir(c,b,a))
        q=self.c.compile(ir(a,b,c))
        self.assertEqual(p,q)
        self.assertEqual([s.id for s in p.steps],["a","b","c"])
        self.assertNotEqual(p.digest,self.c.compile(ir(step(value="different"))).digest)

    def test_invalid_graphs_and_schema(self):
        invalid=[
            ir(step(),step()),
            ir(step(deps=("a",))),
            ir(step(deps=("missing",))),
            ir(step("a",deps=("b",)),step("b",deps=("a",))),
            ir(step(deps=("b","b")),step("b")),
            ir(step(target="unknown")),
            ir(step(op="shell")),
            ir(step(op="mark",value=1)),
            ir(dict(step(),grant=True)),
            ir(dict(step(),arguments={"value":"x","version":"forged"})),
            '{"version":1,"version":1,"steps":[]}',
            '{"version":true,"steps":[]}',
            ir(*[step(str(i)) for i in range(33)]),
            "x"*32769,
        ]
        for raw in invalid:
            with self.subTest(raw=raw[:100]),self.assertRaises(CompileError):
                self.c.compile(raw)

    def test_registry_is_sealed(self):
        with self.assertRaises(CompileError):
            bind_pad(self.registry,Scratchpad(),target="new")
        self.assertEqual(len(self.registry.manifest()),2)

    def test_unsealed_registry_rejected(self):
        r=Registry()
        bind_pad(r,Scratchpad())
        with self.assertRaises(CompileError):
            Compiler(r).compile(ir(step()))


class ExecutionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.journal=Journal(":memory:")
        self.rt=Runtime(self.journal)
        self.pad=Scratchpad()
        self.other=Scratchpad()
        self.registry=Registry()
        for target,body,surface in (("pad","desk",self.pad),("other","other-body",self.other)):
            self.rt.register_body(body)
            for cap in (TEXT_CAP,MARK_CAP):
                self.rt.register(body,cap,surface_capability(surface,cap))
            bind_pad(self.registry,surface,body,target)
        self.registry.seal()
        self.compiler=Compiler(self.registry)

    async def asyncTearDown(self):
        self.journal.close()

    def run_plan(self,*steps,**kwargs):
        return Execution(self.compiler,self.rt,ir(*steps),**kwargs)

    async def test_multibody_dag_review_and_journal(self):
        seen=[]
        run=self.run_plan(step("b",target="other",op="mark",value=True,deps=("a",)),
                          step("a"),event_sink=seen.append)
        a=run.prepare()
        self.assertEqual(a.summary()["arguments"]["value"],"hello")
        self.assertEqual(self.pad.snapshot().text,"")
        self.assertFalse(self.rt.grants)
        first=await run.approve(a.token)
        self.assertEqual(first.status,"verified")
        self.assertEqual(self.journal.lookup(first.action_id).status,"verified")
        self.assertFalse(self.other.snapshot().marked)
        b=run.prepare()
        self.assertEqual(b.step.body,"other-body")
        second=await run.approve(b.token)
        self.assertEqual(second.status,"verified")
        self.assertTrue(self.other.snapshot().marked)
        self.assertEqual(run.status,"completed")
        self.assertEqual(tuple(seen),run.feedback)
        self.assertFalse(self.rt.grants)

    async def test_replayed_or_wrong_token(self):
        run=self.run_plan(step())
        review=run.prepare()
        self.assertEqual((await run.approve("wrong")).status,"denied")
        self.assertEqual((await run.approve(review.token)).status,"verified")
        self.assertEqual((await run.approve(review.token)).status,"denied")
        self.assertEqual(len(run.feedback),1)

    async def test_aba_resource_change_halts(self):
        run=self.run_plan(step("a"),step("b",deps=("a",)))
        review=run.prepare()
        self.pad.set_user_value(TEXT_CAP,"manual")
        self.pad.set_user_value(TEXT_CAP,"")
        self.assertEqual((await run.approve(review.token)).status,"denied")
        self.assertEqual(run.status,"halted")
        self.assertEqual(self.pad.snapshot().text,"")
        with self.assertRaises(ValueError):
            run.prepare()

    async def test_epoch_change_on_other_body_halts_entire_plan(self):
        run=self.run_plan(step("a"),step("b",target="other",deps=("a",)))
        review=run.prepare()
        self.rt.takeover("other-body")
        self.rt.resume("other-body")
        self.assertEqual((await run.approve(review.token)).status,"denied")
        self.assertEqual(self.pad.snapshot().text,"")

    async def test_expired_review_cannot_be_refreshed(self):
        run=self.run_plan(step(),review_seconds=.001)
        review=run.prepare()
        await asyncio.sleep(.02)
        with self.assertRaises(ValueError):
            run.prepare()
        self.assertEqual((await run.approve(review.token)).status,"denied")

    async def test_reject_stops_dependencies(self):
        run=self.run_plan(step("a"),step("b",deps=("a",)))
        review=run.prepare()
        self.assertFalse(run.reject("wrong"))
        self.assertTrue(run.reject(review.token))
        self.assertEqual(run.status,"halted")
        self.assertEqual(self.pad.snapshot().text,"")
        with self.assertRaises(ValueError):
            run.prepare()

    async def test_existing_grant_not_overwritten(self):
        run=self.run_plan(step())
        review=run.prepare()
        self.rt.grant("desk",TEXT_CAP,10)
        existing=self.rt.grants["desk",TEXT_CAP]
        self.assertEqual((await run.approve(review.token)).status,"denied")
        self.assertEqual(self.rt.grants["desk",TEXT_CAP],existing)

    async def test_failed_postcondition_halts_no_retry(self):
        cap=self.rt.adapters["desk",TEXT_CAP]
        async def failed(p):
            return False
        self.rt.adapters["desk",TEXT_CAP]=Capability(cap.validate,cap.execute,failed,cap.current_version)
        run=self.run_plan(step("a"),step("b",target="other",deps=("a",)))
        result=await run.approve(run.prepare().token)
        self.assertEqual(result.status,"unknown")
        self.assertIn("desk",self.rt.paused)
        self.assertEqual(run.status,"halted")
        self.assertEqual(self.other.snapshot().text,"")
        with self.assertRaises(ValueError):
            run.prepare()

    async def test_interrupt_cancels_active_and_fences_all_bodies(self):
        entered=asyncio.Event()
        cap=self.rt.adapters["desk",TEXT_CAP]
        async def slow(p):
            entered.set()
            await asyncio.sleep(30)
        self.rt.adapters["desk",TEXT_CAP]=Capability(cap.validate,slow,cap.verify,cap.current_version)
        run=self.run_plan(step("a"),step("b",target="other",deps=("a",)),action_seconds=2)
        task=asyncio.create_task(run.approve(run.prepare().token))
        await asyncio.wait_for(entered.wait(),1)
        run.interrupt()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(run.status,"halted")
        self.assertEqual(self.rt.paused,{"desk","other-body"})
        self.assertEqual(self.journal.lookup(run.feedback[-1].action_id).status,"unknown")
        self.assertFalse(self.rt.grants)

    async def test_same_body_next_step_reobserves_changed_version(self):
        run=self.run_plan(step("a"),step("b",op="mark",value=True,deps=("a",)))
        a=run.prepare()
        await run.approve(a.token)
        b=run.prepare()
        self.assertNotEqual(a.version,b.version)
        self.assertEqual((await run.approve(b.token)).status,"verified")
        self.assertTrue(self.pad.snapshot().marked)

    async def test_compile_does_not_grant_or_execute(self):
        run=self.run_plan(step())
        self.assertEqual(run.status,"ready")
        self.assertFalse(self.rt.grants)
        self.assertEqual(self.pad.snapshot().text,"")


    async def test_parent_cancellation_swallowed_by_adapter_still_halts(self):
        entered=asyncio.Event()
        cap=self.rt.adapters["desk",TEXT_CAP]
        async def resistant(p):
            entered.set()
            try:
                await asyncio.sleep(30)
            except asyncio.CancelledError:
                await cap.execute(p)
        self.rt.adapters["desk",TEXT_CAP]=Capability(cap.validate,resistant,cap.verify,cap.current_version)
        run=self.run_plan(step("a"),step("b",target="other",deps=("a",)),action_seconds=2)
        task=asyncio.create_task(run.approve(run.prepare().token))
        await asyncio.wait_for(entered.wait(),1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(run.status,"halted")
        self.assertIn("desk",self.rt.paused)
        self.assertEqual(self.journal.lookup(run.feedback[-1].action_id).status,"unknown")
        self.assertEqual(self.other.snapshot().text,"")
        self.assertFalse(self.rt.grants)

    async def test_compiled_parameters_not_rebound_after_review(self):
        r=Registry()
        count=[0]
        def binder(p,v):
            count[0]+=1
            return {"value":p["value"]+str(count[0]),"version":v}
        r.register(Binding("pad","text","desk",TEXT_CAP,"gui",
            lambda p: set(p)=={"value"} and type(p["value"]) is str,
            lambda:self.pad.snapshot().version,binder))
        r.seal()
        run=Execution(Compiler(r),self.rt,ir(step()))
        review=run.prepare()
        self.assertEqual(review.summary()["arguments"]["value"],"hello1")
        self.assertEqual((await run.approve(review.token)).status,"verified")
        self.assertEqual(count,[1])
        self.assertEqual(self.pad.snapshot().text,"hello1")
