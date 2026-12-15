import pytest
from laap_math.application_translation import ApplicationTranslationEngine, MathematicalInsight, TranslationStage

def test_verified_math_becomes_falsifiable_algorithm():
    e=ApplicationTranslationEngine(); e.register(MathematicalInsight("i1","Verified","theorem",True,"mechanism",("AI",)))
    c=e.propose("a1","i1","proof_router","rank search branches","verified proof rate",0.2)
    assert c.stage is TranslationStage.ALGORITHM
    assert e.promote("a1",TranslationStage.BENCHMARK,("bench:1",)).stage is TranslationStage.BENCHMARK

def test_unverified_math_is_blocked():
    e=ApplicationTranslationEngine(); e.register(MathematicalInsight("i1","Unverified","conjecture",False,"unknown",("AI",)))
    with pytest.raises(ValueError): e.propose("a1","i1","model","change","metric",0.5)

def test_deployment_requires_evidence():
    e=ApplicationTranslationEngine(); e.register(MathematicalInsight("i1","Verified","theorem",True,"mechanism",("AI",)))
    e.propose("a1","i1","model","change","metric",0.5)
    with pytest.raises(ValueError): e.promote("a1",TranslationStage.DEPLOYMENT,())
