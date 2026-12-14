from __future__ import annotations

from collections.abc import Mapping

from .models import ContractError, EventContract
from .registry import ContractRegistry


def _validate_observation_accepted(payload: Mapping[str, object]) -> None:
    required = {
        "source_id", "modality", "sequence", "entities", "relations",
        "events", "confidence", "artifact_refs",
    }
    missing = required - set(payload)
    if missing:
        raise ContractError(f"missing observation payload fields: {sorted(missing)}")
    unknown = set(payload) - required
    if unknown:
        raise ContractError(f"unknown observation payload fields: {sorted(unknown)}")
    if not isinstance(payload["source_id"], str) or not payload["source_id"].strip():
        raise ContractError("source_id must be a non-empty string")
    if not isinstance(payload["modality"], str) or not payload["modality"].strip():
        raise ContractError("modality must be a non-empty string")
    sequence = payload["sequence"]
    if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 0:
        raise ContractError("sequence must be a non-negative integer")
    for name in ("entities",):
        if not isinstance(payload[name], Mapping):
            raise ContractError(f"{name} must be an object")
    for name in ("relations", "events", "artifact_refs"):
        if not isinstance(payload[name], (list, tuple)):
            raise ContractError(f"{name} must be an array")
    for name in ("relations", "events"):
        if not all(isinstance(item, Mapping) for item in payload[name]):
            raise ContractError(f"{name} must contain objects")
    if not all(isinstance(item, str) and item for item in payload["artifact_refs"]):
        raise ContractError("artifact_refs must contain non-empty strings")
    confidence = payload["confidence"]
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        raise ContractError("confidence must be numeric")
    if not 0.0 <= float(confidence) <= 1.0:
        raise ContractError("confidence must be in [0, 1]")


def build_default_registry() -> ContractRegistry:
    """Create the canonical in-process registry with LAAP core event types."""
    registry = ContractRegistry()
    registry.register(EventContract(
        event_type="laap.observation.accepted",
        schema_version="1.0.0",
        validate_payload=_validate_observation_accepted,
        description="Normalized semantic observation accepted by NEXUS.",
    ))
    return registry
