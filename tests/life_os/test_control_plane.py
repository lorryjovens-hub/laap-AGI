import time
from laap.life_os.audit import AuditLog
from laap.life_os.envelope import ActionSigner
from laap.life_os.event_store import SQLiteEventStore
from laap.life_os.models import BodyManifest, Event, LifeProcess, ActionRequest
from laap.life_os.policy import PolicyEngine
from laap.life_os.runtime import CognitiveRuntime

def test_runtime_rejects_expired_action_and_wrong_body_capability():
    life = LifeProcess("life-sec", "id-sec")
    rt = CognitiveRuntime(life, policy=PolicyEngine({"display.write"}))
    rt.bind_body(BodyManifest("phone", "Phone", "mobile", ["audio.tts"]))
    rt.start()
    expired = ActionRequest("life-sec", "phone", "display.write", expires_at=time.time() - 1)
    assert rt.execute(expired)["status"] == "expired"
    fresh = ActionRequest("life-sec", "phone", "display.write", expires_at=time.time() + 30)
    assert rt.execute(fresh)["status"] == "denied"

def test_sqlite_event_store_replays_in_order():
    store = SQLiteEventStore()
    events = [Event("a", "test", {"i": i}, "life", sequence=i + 1) for i in range(3)]
    store.append_many(events)
    replay = store.replay("life")
    assert [e.sequence for e in replay] == [1, 2, 3]

def test_audit_chain_and_signed_action():
    audit = AuditLog()
    audit.append("action.authorized", "body-1", "allow")
    audit.append("action.executed", "body-1", "success")
    assert audit.verify()
    signer = ActionSigner(b"test-secret")
    envelope = signer.sign(action_id="a1", life_id="life", body_id="body",
                           capability="display.write", nonce="n1", arguments={"text": "hi"})
    assert signer.verify(envelope)
    assert not signer.verify(envelope, now=envelope.expires_at + 1)
