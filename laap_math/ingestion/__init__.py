"""Ingestion federation for the LAAP Mathematical Universe."""
from .base import SourceConnector, SourceRecord
from .pipeline import IngestionPipeline, IngestionResult
from .registry import SourceRegistry
from .federation import SourceFederation, SourceManifest, CursorState, IngestionCheckpoint
from .catalog import PublicSourceSpec, PUBLIC_MATH_SOURCES, catalog
from .orchestrator import FederatedIngestionOrchestrator
__all__ = ["SourceConnector", "SourceRecord", "IngestionPipeline", "IngestionResult", "SourceRegistry",
           "SourceFederation", "SourceManifest", "CursorState", "IngestionCheckpoint",
           "PublicSourceSpec", "PUBLIC_MATH_SOURCES", "catalog", "FederatedIngestionOrchestrator"]
