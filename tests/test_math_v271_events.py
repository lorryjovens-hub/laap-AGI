from laap_math.events import EventService, EventType, ResearchTraceBridge
from laap_math.research_trace import ResearchTrace


def test_event_service_records_trace_before_publish():
    trace = ResearchTrace()
    service = EventService(trace_bridge=ResearchTraceBridge(trace))
    event = service.emit(EventType.RESEARCH_STARTED, "run-1", {"objective": "prove P"}, 1)
    assert event.event_id
    assert len(trace.list("run-1")) == 1
    assert trace.list("run-1")[0].payload["event_digest"] == event.digest


def test_event_service_publishes_idempotently():
    seen = []
    service = EventService()
    service.bus.subscribe(EventType.RESEARCH_STARTED.value, lambda env: seen.append(env.event.event_id))
    service.emit(EventType.RESEARCH_STARTED, "run-1", {}, 1, event_id="evt-1")
    assert service.publish_pending() == 1
    assert service.publish_pending() == 0
    assert seen == ["evt-1"]
