from laap_math.digital_life import *
def test_research_life_perception_world_homeostasis():
    life=DigitalResearchLife("life1")
    life.set_goal("study a new proof-search mechanism")
    state=life.ingest(SensorySignal("s1","mug",SignalType.RESEARCH_EVENT,{"entities":{"problem:T":"open"}},.9,.9))
    assert state.cycle==1 and life.world.query("problem:T")=="open"
    intent=life.deliberate()
    assert intent and intent.requires_authorization

def test_life_action_boundary_is_bounded():
    life=DigitalResearchLife("life2"); life.set_goal("external side effect")
    intent=life.deliberate()
    assert intent.requires_authorization and intent.risk<=1

def test_learning_updates_world_model():
    life=DigitalResearchLife("life3")
    life.learn({"key":"theorem:T","value":"verified","confidence":.99})
    assert life.world.query("theorem:T")["confidence"]==.99
