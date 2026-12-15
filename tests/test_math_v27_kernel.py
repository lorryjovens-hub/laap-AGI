from laap_math.identity import make_identity, verify_identity
from laap_math.evidence_kernel import Evidence, EvidenceKind, EvidenceTrust
from laap_math.events import DomainEvent, EventEnvelope, EventType, InMemoryEventBus, InMemoryOutbox
from laap_math.research_kernel import ResearchObjective


def test_canonical_identity_is_order_invariant():
    a = make_identity("math", "theorem", {"b": 2, "a": [1, 2]})
    b = make_identity("math", "theorem", {"a": [1, 2], "b": 2})
    assert a == b
    assert verify_identity(str(a), "math", "theorem", {"a": [1, 2], "b": 2})


def test_identity_rejects_non_finite_float():
    import pytest
    with pytest.raises(ValueError):
        make_identity("math", "theorem", {"x": float("nan")})


def test_lean_evidence_has_verification_firewall():
    import pytest
    with pytest.raises(ValueError):
        Evidence("e1", "t1", EvidenceKind.LEAN_KERNEL, EvidenceTrust.VERIFIED, "h", verified=True, verifier="lean")
    e = Evidence("e2", "t1", EvidenceKind.LEAN_KERNEL, EvidenceTrust.VERIFIED, "h", environment_hash="env", verified=True, verifier="lean")
    assert e.trust is EvidenceTrust.VERIFIED


def test_outbox_is_idempotent_and_bus_deduplicates():
    outbox = InMemoryOutbox()
    event = DomainEvent("evt1", EventType.RESEARCH_STARTED, "run1", {"objective": "x"}, 1)
    outbox.append(event)
    outbox.append(event)
    assert len(outbox.records) == 1
    seen = []
    bus = InMemoryEventBus()
    bus.subscribe(EventType.RESEARCH_STARTED.value, lambda env: seen.append(env.event.event_id))
    env = EventEnvelope(event, event.digest)
    bus.publish(env)
    bus.publish(env)
    assert seen == ["evt1"]


def test_objective_identity_is_deterministic():
    a = ResearchObjective.create("prove P", "algebra")
    b = ResearchObjective.create("prove P", "algebra")
    assert a.objective_id == b.objective_id
