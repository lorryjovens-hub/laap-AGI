from laap_math.ingestion.checkpoint_store import MemoryCheckpointStore, CursorCheckpoint
from laap_math.ingestion.scheduler import SourcePolicy, SourceScheduler
from laap_math.ingestion.global_sync import GlobalSyncCoordinator
from laap_math.ingestion.federation import SourceFederation, SourceManifest
from laap_math.ingestion.production import ProductionIngestionRunner
from laap_math.ingestion.base import SourceRecord

class C:
    source_id="x"
    def fetch(self,cursor=None,limit=100):
        yield SourceRecord("x","u","kind","1","record",{"title":"T"})

def test_scheduler_circuit_and_quota():
    s=SourceScheduler([SourcePolicy("x",max_records_per_run=2,min_interval_seconds=0)])
    assert s.acquire("x").max_records_per_run==2
    s.failure("x"); s.failure("x"); s.failure("x")
    try: s.acquire("x"); assert False
    except RuntimeError: pass

def test_incremental_sync_persists_checkpoint():
    f=SourceFederation(); f.register(SourceManifest("x","u","kind","MIT","rev1"))
    store=MemoryCheckpointStore()
    c=GlobalSyncCoordinator(f,store,SourceScheduler([SourcePolicy("x",min_interval_seconds=0)]),
                             ProductionIngestionRunner())
    r=c.sync(C(),"rev1")
    assert r.status=="SUCCEEDED"
    assert store.load("x").revision=="rev1"
