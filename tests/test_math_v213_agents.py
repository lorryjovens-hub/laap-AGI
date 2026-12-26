from laap_math.runtime.agents import project_agent_presence
from laap_math.runtime.models import ResearchEvent, RuntimeStage


def test_agent_presence_projects_latest_stage_event():
    events = [
        ResearchEvent.create("e1", "research.started", RuntimeStage.EXPERIMENT, "exp:1", {}, "trace:1"),
        ResearchEvent.create("e2", "research.verified", RuntimeStage.EVIDENCE, "exp:1", {}, "trace:1"),
        ResearchEvent.create("e3", "research.failed", RuntimeStage.EXPERIMENT, "exp:2", {}, "trace:2"),
    ]
    agents = {a.agent_id: a for a in project_agent_presence(events)}
    assert agents["experiment-agent"].status == "attention"
    assert agents["experiment-agent"].subject_id == "exp:2"
    assert agents["evidence-agent"].status == "verified"
    assert agents["formal-agent"].status == "standby"


def test_motion_event_mapping_is_stable():
    from laap_math.runtime.agents import AGENT_ROLES
    assert any(role[0] == "rsi-agent" and role[2] == "rsi" for role in AGENT_ROLES)
