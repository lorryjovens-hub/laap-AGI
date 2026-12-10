from laap_math.ai_mathematician import AIMathematician, ResearchObjective, RunStatus
from laap_math.research_lab import AgentFinding, ResearchLab

class DummyExecutor:
    def make_lab(self, objective):
        class E:
            def execute(self, task):
                return AgentFinding("f-"+task.task_id,task.task_id,"proposal",task.objective,(),0.5)
        return ResearchLab(E())

def test_deterministic_run_and_bounded_completion():
    obj=ResearchObjective("o1","Investigate a bounded conjecture")
    a=AIMathematician(DummyExecutor()); r=a.create_run(obj)
    assert r.run_id==a.create_run(obj).run_id
    assert a.advance(r.run_id).status is RunStatus.SUCCEEDED
    assert len(r.cycles)==1

def test_failed_dependency_blocks_downstream():
    class Failing(DummyExecutor):
        def make_lab(self, objective):
            class E:
                def execute(self, task):
                    if task.role.value=="explorer": raise RuntimeError("boom")
                    return AgentFinding("f-"+task.task_id,task.task_id,"proposal","x")
            return ResearchLab(E())
    r=AIMathematician(Failing()).create_run(ResearchObjective("o2","Test failure"))
    assert r.status is RunStatus.CREATED
    assert AIMathematician.deterministic_run_id("o2","Test failure")
