from pathlib import Path
import asyncio
from laap_math.research_agent.checkpoints import CheckpointStore
from laap_math.research_agent.replay import CheckpointReplay
from laap_math.research_agent.runtime import ResearchRun, ResearchStep
from laap_math.research_agent.state import RunStatus
from laap_math.research_memory.models import MemoryKind, ResearchMemoryItem
from laap_math.research_memory.store import ResearchMemoryStore
from laap_math.research_memory.replay import ResearchMemoryReplay
from laap_math.sandbox import DockerSandbox
from laap_math.verification.lean.parser import parse_diagnostics

def test_checkpoint_roundtrip_and_hash_chain(tmp_path):
    store=CheckpointStore(tmp_path)
    run=ResearchRun("r1","p1","prove x")
    run.status=RunStatus.RUNNING
    run.steps.append(ResearchStep(1,"CALCULATE","2",{"ok":True}))
    store.save(run)
    run.steps.append(ResearchStep(2,"REFLECT","done"))
    store.save(run)
    loaded=store.load("r1")
    assert loaded is not None and len(loaded.steps)==2
    assert CheckpointReplay(tmp_path).verify_chain("r1")
    path=Path(tmp_path)/"r1.jsonl"
    text=path.read_text()
    path.write_text(text.replace('"hash":','"hash":"tampered", "old":',1))
    assert not CheckpointReplay(tmp_path).verify_chain("r1")

def test_memory_replay_filters_failures():
    store=ResearchMemoryStore()
    store.put(ResearchMemoryItem("a","r1",MemoryKind.EVIDENCE,"proof"))
    store.put(ResearchMemoryItem("b","r1",MemoryKind.FAILURE,"bad proof"))
    store.put(ResearchMemoryItem("c","r1",MemoryKind.COUNTEREXAMPLE,"n=7"))
    assert [x.id for x in ResearchMemoryReplay(store).failures("r1")]==["b","c"]

def test_lean_diagnostics_parser():
    ds=parse_diagnostics("Main.lean:12:4: error: unknown identifier 'x'","")
    assert ds[0].severity=="error" and ds[0].line==12 and ds[0].column==4

def test_sandbox_never_falls_back_to_host(tmp_path):
    async def run():
        r=await DockerSandbox(image="definitely-not-present").run(["python","-c","print(1)"])
        assert r.ok is False
    asyncio.run(run())
