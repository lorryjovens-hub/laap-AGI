from ..application_translation import ApplicationTranslationEngine, MathematicalInsight
def seed_application_engine():
    e=ApplicationTranslationEngine()
    e.register(MathematicalInsight("insight:formal-proof-search","Formal proof search as a verified optimization loop","Lean-verified theorem/proof results",True,"Proof generation is search over a machine-checkable state space.",("AI","formal-methods","software-verification")))
    e.register(MathematicalInsight("insight:complexity-structure","Mathematical structure as an algorithm-design signal","Verified complexity/structure result",True,"Structural bounds can guide search pruning, scheduling and representation.",("algorithms","AI","optimization")))
    return e
