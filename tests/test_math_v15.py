from laap_math.evaluation import EvaluationCase,ResearchEvaluator
from laap_math.observability.research import MemoryMetricSink,ResearchMetric
from laap_math.research_execution import CitationExporter,EvidenceBundle,EvidenceItem,MemoryResearchStore,ResearchExecutionService,ResearchJobStatus

def test_session_job():
 s=MemoryResearchStore(); x=ResearchExecutionService(s); session=x.create_session("u"); job=x.enqueue(session.session_id,"prove A")
 assert s.get_job(job.job_id).status is ResearchJobStatus.QUEUED

def test_evidence_bundle():
 b=EvidenceBundle.build("run",[EvidenceItem("e","source","A","abc","mathlib","rev")])
 assert len(b.bundle_hash)==64
 assert CitationExporter.to_records(b)[0]["source_id"]=="mathlib"

def test_evaluation():
 r=ResearchEvaluator(lambda q:[{"entity_id":"a"}]).evaluate([EvaluationCase("c","q",frozenset({"a","b"}))])[0]
 assert r.missing_ids==frozenset({"b"}) and not r.passed

def test_metrics():
 sink=MemoryMetricSink(); sink.record(ResearchMetric("research.latency",.1,"seconds")); assert sink.metrics[0].name=="research.latency"
