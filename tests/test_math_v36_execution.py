import asyncio
from datetime import datetime, timezone
from laap_math.research_execution import AutonomousResearchExecutionPlane,ExecutionOutput
from laap_math.research_queue import MemoryResearchQueue,QueueItem,QueueState
from laap_math.research_scheduler import ResearchJob,ResearchJobKind,ResearchJobStatus
from laap_math.model_harness.models import MathTaskType
from laap_math.evidence_kernel import Evidence,EvidenceKind,EvidenceTrust
def job(jid="j1"): return ResearchJob(jid,"o1","c1",ResearchJobKind.PROOF_SEARCH,MathTaskType.PROOF_SEARCH,100,status=ResearchJobStatus.QUEUED)
def ev(): return Evidence("e1","j1",EvidenceKind.MODEL_OUTPUT,EvidenceTrust.SUPPORT,"h")
def test_execution_success_never_upgrades_model_output():
    q=MemoryResearchQueue(); q.enqueue(QueueItem("j1",datetime.now(timezone.utc)))
    async def run(j): return ExecutionOutput("candidate generated",(ev(),))
    r=asyncio.run(AutonomousResearchExecutionPlane(queue=q,jobs={"j1":job()},executor=run).run_once("w1"))
    assert r.state is QueueState.SUCCEEDED and r.research_result is not None and not r.research_result.verified
def test_execution_failure_retries_and_is_recorded():
    q=MemoryResearchQueue(); q.enqueue(QueueItem("j1",datetime.now(timezone.utc),max_attempts=2))
    async def run(j): raise RuntimeError("lean candidate rejected")
    r=asyncio.run(AutonomousResearchExecutionPlane(queue=q,jobs={"j1":job()},executor=run).run_once("w1"))
    assert r.state is QueueState.QUEUED and r.research_result.failure is not None and q.items["j1"].attempts==1
