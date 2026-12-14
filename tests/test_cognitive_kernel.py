from laap_math.cognitive_kernel import CognitiveKernel
from laap_math.digital_life import DigitalResearchLife

def test_external_action_is_not_authorized():
    life=DigitalResearchLife("test-life")
    k=CognitiveKernel()
    d=k.authorize({"action":"deploy","risk":.2,"requires_authorization":False})
    assert not d.allowed
    assert d.requires_authorization

def test_bounded_research_action_can_pass_kernel_policy():
    k=CognitiveKernel()
    d=k.authorize({"action":"hypothesize","risk":.1,"requires_authorization":False})
    assert d.allowed
