from laap_math.ingestion.normalize import canonical_key
from laap_math.ingestion.raw_store import FileRawArtifactStore
from laap_math.ingestion.production import ProductionIngestionRunner
from laap_math.ingestion.base import SourceRecord
import tempfile

class FakeConnector:
    source_id = "test"
    def fetch(self, cursor=None, limit=100):
        yield SourceRecord("test", "https://example.test/1", "test", "1", "paper", {"title": "A theorem"})
        yield SourceRecord("test", "https://example.test/2", "test", "2", "paper", {"title": "A theorem"})

def test_canonical_identity_is_deterministic():
    assert canonical_key("paper", {"title": "A theorem"}) == canonical_key("paper", {"title": "  A   theorem "})

def test_production_runner_deduplicates():
    rows = []
    run = ProductionIngestionRunner(sink=rows.append).run(FakeConnector(), "rev1")
    assert run.status == "SUCCEEDED"
    assert run.fetched == 2 and run.accepted == 1 and run.duplicates == 1
    assert rows[0]["canonical_id"]

def test_raw_artifact_is_content_addressed():
    with tempfile.TemporaryDirectory() as d:
        store = FileRawArtifactStore(d)
        a = store.put("test", "https://x", "rev1", b"hello", "text/plain")
        b = store.put("test", "https://x", "rev1", b"hello", "text/plain")
        assert a.artifact_hash == b.artifact_hash
        assert a.size_bytes == 5
