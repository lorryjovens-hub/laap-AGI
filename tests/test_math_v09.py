from laap_math.ingestion.catalog import catalog
from laap_math.ingestion.connectors import StaticConnector
from laap_math.ingestion.base import SourceRecord
from laap_math.ingestion.federation import SourceFederation, SourceManifest
from laap_math.ingestion.orchestrator import FederatedIngestionOrchestrator
from laap_math.ingestion.pipeline import IngestionPipeline

def test_public_catalog_contains_core_sources():
    ids = {s.source_id for s in catalog()}
    assert {"openalex","arxiv","oeis","lmfdb","mathlib","formal-conjectures","minif2f"} <= ids

def test_federated_ingestion_is_revision_and_cursor_aware():
    federation = SourceFederation()
    federation.register(SourceManifest("demo","local","test","MIT","rev-001"))
    connector = StaticConnector("demo","test",[
        SourceRecord("demo","local","test","1","theorem",{"name":"a"}),
        SourceRecord("demo","local","test","2","theorem",{"name":"b"}),
    ])
    checkpoint = FederatedIngestionOrchestrator(federation, IngestionPipeline()).run(connector, limit=2)
    assert checkpoint.revision == "rev-001"
    assert checkpoint.cursor == "2"
    assert checkpoint.checkpoint_hash
