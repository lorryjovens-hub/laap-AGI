import hashlib
from laap_math.runtime.migrations import MigrationRunner
from laap_math.runtime.artifacts import ContentAddressedArtifactStore
from laap_math.runtime.event_store import EventStore
from laap_math.runtime.evidence_kernel import EvidenceKernel
from laap_math.runtime.models import RuntimeStage
from laap_math.runtime.capability_ledger import CapabilityLedger

def test_evidence_kernel_binds_artifact_and_trace(tmp_path):
    import sqlite3
    db=sqlite3.connect(":memory:"); db.row_factory=sqlite3.Row
    MigrationRunner(db).upgrade()
    artifacts=ContentAddressedArtifactStore(db,str(tmp_path))
    events=EventStore(db)
    from laap_math.runtime.models import ResearchEvent
    event=ResearchEvent("e1","research.evidence",RuntimeStage.EVIDENCE,"n1",{"ok":True},"2026-12-14T00:00:00+00:00","t1")
    events.append(event)
    artifact=artifacts.put_bytes(b"proof",{"source":"test"})
    evidence={"evidence_id":"ev1","artifact_id":artifact.artifact_id,"trace_id":"t1",
              "status":"kernel_verified","proof_hash":hashlib.sha256(b"proof").hexdigest()}
    result=EvidenceKernel(artifacts,events).verify(evidence)
    assert result.accepted
    assert result.artifact_verified and result.trace_verified

def test_capability_ledger_requires_accepted_decision():
    import sqlite3
    db=sqlite3.connect(":memory:"); db.row_factory=sqlite3.Row
    MigrationRunner(db).upgrade()
    db.execute("""INSERT INTO mug_evidence_decisions
      (decision_id,evidence_id,decision,evidence_digest,reasons_json) VALUES
      ('d1','e1','reject','x','[]')"""); db.commit()
    ledger=CapabilityLedger(db)
    try:
        ledger.append(node_id="n1",capability="proof-search",metric="accuracy",
          baseline_score=.5,candidate_score=.6,absolute_delta=.1,relative_delta=.2,
          confidence=.9,evidence_id="e1",evidence_digest="x",trace_id=None,decision_id="d1")
        assert False
    except ValueError:
        pass
