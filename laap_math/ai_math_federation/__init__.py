"""Federated ingestion of public AI-generated mathematical research artifacts."""
from .models import AIResearchSource, AIResearchArtifact, VerificationLevel
from .catalog import DEFAULT_AI_MATH_SOURCES, DEFAULT_AI_MATH_ARTIFACTS
from .ingest import AIMathFederation
__all__=["AIResearchSource","AIResearchArtifact","VerificationLevel","DEFAULT_AI_MATH_SOURCES","DEFAULT_AI_MATH_ARTIFACTS","AIMathFederation"]
