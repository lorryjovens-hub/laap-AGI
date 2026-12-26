from laap_math.runtime.evidence_gate import EvidenceVerificationGate,GateDecision

def test_verified_lean_evidence_is_accepted():
    r=EvidenceVerificationGate().evaluate({"evidence_id":"e1","status":"kernel_verified","proof_hash":"abc","sandbox":{"network_enabled":False,"production_mutation":False}})
    assert r.decision==GateDecision.ACCEPT
    assert r.reproducible and r.verified

def test_missing_reproducibility_is_rejected():
    r=EvidenceVerificationGate().evaluate({"evidence_id":"e2","status":"succeeded","sandbox":{"network_enabled":False,"production_mutation":False}})
    assert r.decision==GateDecision.REJECT
