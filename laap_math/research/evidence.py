import hashlib,json,math
from .models import EvidenceRecord,WorkerResult,StatisticalEvaluation
class EvidenceStore:
    def __init__(self): self.records={}
    def record(self,result,evaluation=None):
        payload={"experiment_id":result.experiment_id,"artifacts":result.artifacts,"refs":result.evidence_refs,"metrics":result.metrics,"evaluation":evaluation.__dict__ if evaluation else None}
        digest=hashlib.sha256(json.dumps(payload,sort_keys=True,default=str).encode()).hexdigest()
        checks={"finite_metrics":all(isinstance(x,(int,float)) and math.isfinite(x) for x in result.metrics.values()),"artifacts_present":bool(result.artifacts),"evidence_refs_present":bool(result.evidence_refs),"completed":result.status.value=="completed"}
        eid=f"evidence:{result.experiment_id}"; record=EvidenceRecord(eid,result.experiment_id,"benchmark",result.artifacts,checks,digest); self.records[eid]=record; return record
