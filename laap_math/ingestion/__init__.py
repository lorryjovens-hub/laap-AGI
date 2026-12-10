"""Ingestion federation for the LAAP Mathematical Universe."""
from .base import SourceConnector, SourceRecord
from .pipeline import IngestionPipeline, IngestionResult
from .registry import SourceRegistry
__all__ = ["SourceConnector", "SourceRecord", "IngestionPipeline", "IngestionResult", "SourceRegistry"]
