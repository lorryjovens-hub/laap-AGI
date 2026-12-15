from laap.life_os.action import ActionEngine, ActionIR
from laap.life_os.adapters import EwokOSAdapter, KudaAdapter
from laap.life_os.capability import Capability, CapabilityGraph
from laap.life_os.fabric import FabricMessage, InMemoryNeuralFabric
from laap.life_os.identity import IdentityAuthority
from laap.life_os.memory import MemoryFabric, MemoryItem
from laap.life_os.models import BodyManifest, LifeProcess, WorldEntity
from laap.life_os.policy import PolicyEngine
from laap.life_os.registry import BodyRegistry
from laap.life_os.world import WorldStore


def test_identity_delegation_is_body_scoped_and_revocable():
    authority = IdentityAuthority("life-root")
    token = authority.issue("life-1", "phone-1", "display.write", ttl_s=60)
    assert authority.verify(token)
    assert token.body_id == "phone-1"
    authority.revoke(token.token_id)
    assert not authority.verify(token)


def test_capability_graph_routes_without_device_binding():
    registry = BodyRegistry()
    registry.register(BodyManifest("phone-1", "Phone", "mobile", ["display.write"]))
    registry.register(BodyManifest("pc-1", "PC", "desktop", ["code.execute"]))
    graph = CapabilityGraph(registry)
    graph.register(Capability("display.write"))
    assert graph.route("display.write").body_id == "phone-1"


def test_world_is_idempotent_and_replayable():
    world = WorldStore()
    entity = WorldEntity("phone-1", "body", {"online": True})
    world.upsert_entity(entity)
    world.observe({"source": "phone-1", "kind": "location", "value": "shenzhen"})
    before = world.snapshot()
    replayed = world.replay()
    assert replayed["version"] == before["version"]
    assert replayed["entities"]["phone-1"]["attributes"]["online"] is True


def test_memory_consolidation():
    memory = MemoryFabric()
    item = MemoryItem(kind="episodic", content={"event": "demo"}, importance=0.9, tier="M1")
    memory.commit(item)
    assert memory.consolidate() == [item.memory_id]
    assert memory.get(item.memory_id).tier == "M2"


def test_fabric_order_and_offline_queue():
    fabric = InMemoryNeuralFabric()
    fabric.publish(FabricMessage("sensor.event", "phone-1", {"x": 1}, target="brain"))
    fabric.publish(FabricMessage("sensor.event", "pc-1", {"x": 2}, target="brain"))
    messages = fabric.consume("brain")
    assert [m.sequence for m in messages] == [1, 2]
    assert fabric.pending("brain") == 0


def test_action_pipeline_issues_delegation():
    life = LifeProcess("life-1", "root")
    registry = BodyRegistry()
    registry.register(BodyManifest("phone-1", "Phone", "mobile", ["display.write"]))
    graph = CapabilityGraph(registry)
    graph.register(Capability("display.write"))
    from laap.life_os.runtime import CognitiveRuntime
    runtime = CognitiveRuntime(life, policy=PolicyEngine({"display.write"}))
    runtime.bind_body(registry.get("phone-1"))
    engine = ActionEngine(runtime, IdentityAuthority("root"), graph)
    action = ActionIR(life_id="life-1", capability="display.write", arguments={"text": "hello"})
    assert engine.propose(action).status == "routed"
    result = engine.execute(action)
    assert result.status == "executed"
    assert result.verified


def test_kernel_adapters_have_explicit_boundaries():
    assert KudaAdapter().name == "kuda"
    assert EwokOSAdapter().name == "ewokos"
