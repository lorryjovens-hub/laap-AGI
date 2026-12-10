"""Ingestion federation for the LAAP Mathematical Universe."""
from .base import SourceConnector, SourceRecord
from .pipeline import IngestionPipeline, IngestionResult
from .registry import SourceRegistry
from .federation import SourceFederation, SourceManifest, CursorState, IngestionCheckpoint
from .catalog import PublicSourceSpec, PUBLIC_MATH_SOURCES, catalog
from .orchestrator import FederatedIngestionOrchestrator
from .http import HttpClient, HttpResponse
from .raw_store import FileRawArtifactStore, RawArtifact
from .connectors_prod import HttpSourceConnector, ArxivAtomConnector, GithubJsonConnector
from .normalize import CanonicalRecord, canonical_key, normalize_record
from .production import IngestionRun, ProductionIngestionRunner
__all__ = ["SourceConnector", "SourceRecord", "IngestionPipeline", "IngestionResult", "SourceRegistry",
           "SourceFederation", "SourceManifest", "CursorState", "IngestionCheckpoint",
           "PublicSourceSpec", "PUBLIC_MATH_SOURCES", "catalog", "FederatedIngestionOrchestrator",
           "HttpClient", "HttpResponse", "FileRawArtifactStore", "RawArtifact",
           "HttpSourceConnector", "ArxivAtomConnector", "GithubJsonConnector",
           "CanonicalRecord", "canonical_key", "normalize_record", "IngestionRun",
           "ProductionIngestionRunner"]

from .scheduler import SourcePolicy, SchedulerState, SourceScheduler
from .checkpoint_store import CursorCheckpoint, CheckpointStore, MemoryCheckpointStore, PostgresCheckpointStore
from .global_sync import SyncResult, GlobalSyncCoordinator
