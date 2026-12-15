import sqlite3
from laap_math.runtime import EventStore, UnifiedResearchRuntime
from laap_math.runtime.models import RuntimeStage

def test_runtime_health_invariants():
    runtime=UnifiedResearchRuntime(EventStore(sqlite3.connect(":memory:")))
    health=runtime.health()
    assert health.version=="2.11.0"
    assert health.invariants["production_mutation_disabled"]
    assert health.invariants["evidence_required"]

def test_event_log_is_hash_linked():
    store=EventStore(sqlite3.connect(":memory:"))
    runtime=UnifiedResearchRuntime(store)
    event1,d1=runtime.emit("research.started",RuntimeStage.EXPERIMENT,"exp:1",{},trace_id="trace:1")
    event2,d2=runtime.emit("research.completed",RuntimeStage.EVIDENCE,"exp:1",{"score":1.0},trace_id="trace:1")
    assert d1 != d2
    events=store.trace("trace:1")
    assert len(events)==2
    assert events[0]["event_hash"]==d1
    assert events[1]["parent_event_id"] is None
    assert events[1]["parent_hash"] == d1
    assert store.verify_trace("trace:1")["verified"]


def test_recent_event_feed_returns_newest_events():
    store=EventStore(sqlite3.connect(":memory:"))
    runtime=UnifiedResearchRuntime(store)
    runtime.emit("research.started",RuntimeStage.EXPERIMENT,"exp:1",{},trace_id="trace:1")
    runtime.emit("research.verified",RuntimeStage.EVIDENCE,"exp:1",{"verified":True},trace_id="trace:1")
    events=store.recent(1)
    assert len(events)==1
    assert events[0]["event_type"]=="research.verified"
