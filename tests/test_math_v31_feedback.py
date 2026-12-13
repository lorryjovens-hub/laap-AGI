from laap_math.evidence_kernel import Evidence,EvidenceKind,EvidenceTrust
from laap_math.failure_graph import FailureGraph,FailureKind
from laap_math.research_feedback import ResearchFeedbackService,ResearchResultKind
from laap_math.research_scheduler import ResearchJob,ResearchJobKind,ResearchJobStatus
from laap_math.model_harness.models import MathTaskType

def job():
    return ResearchJob("j1","o1","c1",ResearchJobKind.PROOF_SEARCH,MathTaskType.PROOF_SEARCH,500,status=ResearchJobStatus.RUNNING,attempt=1)

def test_verified_result_requires_preverified_evidence():
    svc=ResearchFeedbackService()
    e=Evidence("e1","c1",EvidenceKind.LEAN_KERNEL,EvidenceTrust.VERIFIED,"h",environment_hash="env",verifier="lean",verified=True)
    r=svc.record_success(job(),summary="kernel checked",evidence=(e,))
    assert r.kind is ResearchResultKind.VERIFIED and r.verified

def test_model_output_cannot_become_verified():
    svc=ResearchFeedbackService()
    e=Evidence("e1","c1",EvidenceKind.MODEL_OUTPUT,EvidenceTrust.SUPPORT,"h")
    r=svc.record_success(job(),summary="proposal",evidence=(e,))
    assert r.kind is ResearchResultKind.EVIDENCE and not r.verified

def test_failure_is_retained():
    graph=FailureGraph(); svc=ResearchFeedbackService(failure_graph=graph)
    r=svc.record_failure(job(),kind=FailureKind.PROOF_FAILURE,message="no proof found")
    assert r.failure is not None
    assert graph.by_objective("o1")[0].fingerprint == r.failure.fingerprint
