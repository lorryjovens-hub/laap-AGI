from laap_math.exploration import Domain, ExplorationEngine, MultidisciplinaryPlanner, ResearchMethod, ExplorationStatus, ExplorationResult

def test_multidisciplinary_plan_spans_domains():
    engine=ExplorationEngine(MultidisciplinaryPlanner())
    q=engine.create_question("quantum materials","Can a new mathematical structure improve a material model?",[Domain.MATHEMATICS,Domain.PHYSICS,Domain.MATERIALS],[ResearchMethod.FORMAL_PROOF,ResearchMethod.SIMULATION,ResearchMethod.EXPERIMENT])
    plan=engine.plan(q)
    assert len(plan.domain_roles)==3
    assert "formalize" in plan.domain_roles.values()
    assert "model" in plan.domain_roles.values()

def test_synthesis_requires_evidence():
    engine=ExplorationEngine(MultidisciplinaryPlanner())
    q=engine.create_question("test","test",[Domain.MATHEMATICS,Domain.COMPUTER_SCIENCE],[ResearchMethod.CROSS_DOMAIN])
    plan=engine.plan(q)
    pending=ExplorationResult("r1",plan.plan_id,Domain.MATHEMATICS,("unsupported claim",),(),.9,ExplorationStatus.COMPLETED)
    accepted=ExplorationResult("r2",plan.plan_id,Domain.COMPUTER_SCIENCE,("verified claim",),("evidence:1",),.8,ExplorationStatus.EVIDENCE_READY)
    out=engine.synthesize(plan,[pending,accepted])
    assert out["accepted_results"]==1
    assert out["claims"]==["verified claim"]
