import pytest

from laap_math.research.persistence import ResearchStore


def test_digital_life_goal_starts_persistent_scientific_cycle(tmp_path):
    store = ResearchStore(str(tmp_path / "mug-v67.db"))
    life = store.create_digital_life("life:v67")
    goal = store.add_life_goal("life:v67", "Explain anomalous observation", priority=0.9)
    assert goal["goal_id"] == life.state.active_goal

    store.ingest_life_signal("life:v67", {
        "signal_id": "signal:v67:1",
        "source": "test",
        "type": "observation",
        "content": {"phenomenon": "unexpected variance"},
        "salience": 0.95,
        "confidence": 0.8,
    })

    cycle = store.run_life_research_cycle("life:v67")
    assert cycle["life_id"] == "life:v67"
    assert cycle["job_ids"]
    assert cycle["hypothesis_ids"]
    assert store.life_discovery_history("life:v67")[0]["cycle_id"] == cycle["cycle_id"]

    child = store.run_life_research_cycle(
        "life:v67", parent_cycle_id=cycle["cycle_id"], max_depth=3
    )
    assert child["depth"] == 1
    assert child["parent_cycle_id"] == cycle["cycle_id"]


def test_digital_life_cycle_requires_goal_and_bounds_depth(tmp_path):
    store = ResearchStore(str(tmp_path / "mug-v67-bounds.db"))
    store.create_digital_life("life:v67:bounds")
    with pytest.raises(ValueError, match="active research goal"):
        store.run_life_research_cycle("life:v67:bounds")

    store.add_life_goal("life:v67:bounds", "Investigate a conjecture")
    parent = store.run_life_research_cycle("life:v67:bounds", max_depth=1)
    with pytest.raises(ValueError, match="depth budget exhausted"):
        store.run_life_research_cycle(
            "life:v67:bounds", parent_cycle_id=parent["cycle_id"], max_depth=1
        )
