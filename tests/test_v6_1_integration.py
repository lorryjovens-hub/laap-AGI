from laap.scientific_runtime import DiscoveryIntegration,DiscoveryState
def test_end_to_end_discovery_cycle_reaches_execution_boundary():
    i=DiscoveryIntegration()
    c=i.ingest("life:x",[{"id":"a","modality":"vision","timestamp_ms":1,"content_ref":"img","confidence":.9}])
    r=i.run_question(c,"Why is the observed state anomalous?",["physics","mathematics"])
    assert r["state"]=="execute"
    assert len(r["tasks"])>=4
    assert c.digest()
def test_evidence_gate_changes_cycle_state():
    i=DiscoveryIntegration(); c=i.ingest("life:x",[{"id":"a","modality":"text","timestamp_ms":1,"content_ref":"x"}])
    i.run_question(c,"Test","mathematics")
    assert i.observe_result(c,{"accepted":True,"evidence_id":"ev1"})
    assert c.state==DiscoveryState.SYNTHESIZE
