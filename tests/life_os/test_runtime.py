from laap.life_os.models import BodyManifest,LifeProcess,LifeState,ActionRequest
from laap.life_os.policy import PolicyEngine
from laap.life_os.runtime import CognitiveRuntime
def test_life_and_body_flow():
    life=LifeProcess("life-1","id-1",memory_namespace="life-1"); rt=CognitiveRuntime(life,policy=PolicyEngine({"display.write"})); rt.bind_body(BodyManifest("phone-1","Phone","mobile",["display.write"],["camera"],["display"])); rt.start(); assert life.state is LifeState.ACTIVE
    result=rt.execute(ActionRequest("life-1","phone-1","display.write",{"text":"hello"})); assert result["status"]=="accepted"
def test_policy_denies_unknown_capability():
    life=LifeProcess("life-2","id-2",memory_namespace="life-2"); rt=CognitiveRuntime(life,policy=PolicyEngine(set())); rt.bind_body(BodyManifest("pc-1","PC","desktop",["shell.exec"])); rt.start(); result=rt.execute(ActionRequest("life-2","pc-1","shell.exec")); assert result["status"]=="denied"
