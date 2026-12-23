"""Regression tests for existing cognitive core, no device or LLM needed."""
import json
import logging
from types import SimpleNamespace

import pytest

from laap.agi.central_brain import CentralBrain, TaskStatus
from laap.agi.cognitive_bus import CognitiveBus
from laap.agi.cognitive_bus_sync import CognitiveBusSyncNode


def agent(name, caps):
    return SimpleNamespace(agent_id=name, name=name, capabilities=caps, role="worker")


def brain_with(*agents):
    brain = CentralBrain()
    online = list(agents)
    brain.integrate(SimpleNamespace(get_online_agents=lambda: list(online)), None)
    return brain, online


@pytest.mark.parametrize("initial", [TaskStatus.ASSIGNED, TaskStatus.RUNNING])
def test_disconnect_never_redispatches(initial):
    brain, online = brain_with(agent("desktop", ["app.open"]))
    task = brain.submit_task("open application", ["app.open"])
    assert brain.decision_cycle().tasks_assigned == [task]
    task.status = initial
    online[:] = [agent("mobile", ["app.open"])]
    result = brain.decision_cycle()
    assert result.tasks_outcome_unknown == [task]
    assert task.status == TaskStatus.OUTCOME_UNKNOWN
    assert task.assigned_to == "desktop"
    assert result.dead_agents_reassigned == 0
    assert brain.decision_cycle().tasks_assigned == []
    assert brain.get_execution_plan()["outcome_unknown"] == 1
    brain.report_completion(task.task_id)
    brain.report_completion(task.task_id, agent_id="mobile")
    assert task.status == TaskStatus.OUTCOME_UNKNOWN
    brain.report_completion(task.task_id, agent_id="desktop", result="receipt")
    assert task.status == TaskStatus.DONE
    brain.report_completion(task.task_id, success=False, agent_id="desktop")
    assert task.status == TaskStatus.DONE
    assert task.result == "receipt"
    assert brain.agent_loads["desktop"].completed_tasks == 1


def test_capability_ids_require_full_exact_match():
    brain, online = brain_with(agent("partial", ["file.read"]),
                               agent("similar", ["file.read", "file.writer"]))
    task = brain.submit_task("edit file", ["file.read", "file.write"])
    assert not brain.decision_cycle().tasks_assigned
    assert task.status == TaskStatus.QUEUED
    online.append(agent("full", ["file.read", "file.write"]))
    assert brain.decision_cycle().tasks_assigned == [task]
    assert task.assigned_to == "full"


def test_atomic_checkpoint_preserves_last_good_state(tmp_path, monkeypatch):
    bus = CognitiveBus()
    path = tmp_path / "state.json"
    bus._state_file = str(path)
    assert bus.save_state()
    previous = path.read_bytes()
    assert json.loads(previous)["version"] == "1.0"
    bus.cycle_count += 1

    def fail_replace(*args):
        raise OSError("simulated failure")

    monkeypatch.setattr("laap.agi.cognitive_bus.os.replace", fail_replace)
    assert not bus.save_state()
    assert path.read_bytes() == previous
    assert list(tmp_path.iterdir()) == [path]


def test_ephemeral_psk_not_logged(caplog, monkeypatch):
    monkeypatch.delenv("LAAP_BUS_PSK", raising=False)
    key = "test-secret-should-never-appear"
    monkeypatch.setattr("laap.agi.cognitive_bus_sync.secrets.token_hex", lambda _: key)
    with caplog.at_level(logging.WARNING):
        CognitiveBusSyncNode("test")
    assert "ephemeral key" in caplog.text
    assert key not in caplog.text
