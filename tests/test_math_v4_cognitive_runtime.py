import json

from laap_math.digital_life import DigitalResearchLife, SensorySignal, SignalType
from laap_math.digital_life.cognition import Goal
from laap_math.research.persistence import ResearchStore


def test_life_persistence_hydrates_state_goals_and_signals(tmp_path):
    store = ResearchStore(str(tmp_path / "life.db"))
    life = store.create_digital_life("persisted")
    life.add_goal(Goal("root", "prove theorem", 3))
    life.set_goal("prove theorem")
    store.save_life_cognition(life)
    store.ingest_life_signal("persisted", {
        "signal_id": "s1", "source": "mug", "type": "research_event",
        "content": {"entities": {"theorem": "T"}}, "salience": .9, "confidence": .95,
    })

    restored = store.load_digital_life("persisted")
    assert restored is not life
    assert restored.self_model.identity == "persisted"
    assert restored.state.active_goal == "prove theorem"
    assert restored.perception.buffer[0].signal_id == "s1"
    assert restored.goals.top().goal_id == "root"


def test_cognitive_cycle_is_durable(tmp_path):
    store = ResearchStore(str(tmp_path / "cycle.db"))
    life = store.create_digital_life("c1")
    life.set_goal("research")
    cycle = store.run_cognitive_cycle("c1")
    row = store.db.execute("SELECT cycle_id FROM mug_life_cycles WHERE cycle_id=?", (cycle["cycle_id"],)).fetchone()
    assert row is not None


def test_life_trace_hash_chain_verifies(tmp_path):
    store = ResearchStore(str(tmp_path / "trace.db"))
    store.create_digital_life("trace-life")
    store.ingest_life_signal("trace-life", {
        "signal_id": "trace-s1", "source": "mug", "type": "research_event",
        "content": {"entities": {"problem": "P"}}, "salience": .8, "confidence": .9,
    })
    result = store.verify_life_trace("trace-life")
    assert result["verified"] is True
    assert result["events"] >= 1


def test_execute_cognitive_cycle_only_creates_bounded_research_job(tmp_path):
    store = ResearchStore(str(tmp_path / "execute.db"))
    life = store.create_digital_life("exec-life")
    life.set_goal("investigate P")
    result = store.run_cognitive_cycle("exec-life", execute=True)
    assert result["authority"]["allowed"] is True
    assert result["execution"]["action"] == "research"
    assert result["execution"]["status"] == "queued"
