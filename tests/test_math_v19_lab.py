from laap_math.research_lab import *
from laap_math.research_planner import ResearchPlanner
class E:
    def execute(self,task):
        return AgentFinding(task.task_id+"-f",task.task_id,"result","ok",confidence=.9)
def test_planner_builds_bounded_dag():
    lab=ResearchLab(E()); plan=ResearchPlanner().build(lab,"run1","prove something")
    assert len(plan.task_ids)==7
    out=lab.run(32)
    assert len(out)==7 and all(x.state is LabTaskState.SUCCEEDED for x in out)
def test_dependencies_gate_execution():
    lab=ResearchLab(E()); b=lab.add_task("r",ResearchAgentRole.PROOF,"proof",("missing",))
    assert lab.run_once() is None and b.state is LabTaskState.PROPOSED
