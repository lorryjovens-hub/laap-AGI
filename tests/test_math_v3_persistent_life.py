from laap_math.digital_life import DigitalResearchLife, SensorySignal, SignalType
from laap_math.digital_life.cognition import Goal, AttentionSystem
from laap_math.digital_life.goals import GoalHierarchy

def test_attention_ranks_salient_research_signal():
    a=AttentionSystem()
    signals=[SensorySignal("a","mug",SignalType.RESEARCH_EVENT,{},.9,.9),SensorySignal("b","mug",SignalType.SYSTEM,{},.1,.5)]
    assert a.select(signals)[0]["signal"]["signal_id"]=="a"

def test_goal_hierarchy_requires_parent():
    g=GoalHierarchy(); g.add(Goal("root","research",3))
    g.add(Goal("child","prove",2,"root",.9))
    assert g.top().goal_id=="root"

def test_self_model_and_reflection_exist():
    life=DigitalResearchLife("life")
    assert life.self_model.identity=="life"
    life.set_goal("prove theorem")
    life.deliberate()
    assert "questions" in life.reflect()
