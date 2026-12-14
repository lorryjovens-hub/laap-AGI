from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

_EVENT_TYPE = re.compile(r"^[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+$")
_SCHEMA_VERSION = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")


class ContractError(ValueError):
    """Raised when an event violates a canonical contract."""


@dataclass(frozen=True)
class EventContract:
    event_type: str
    schema_version: str
    validate_payload: Callable[[Mapping[str, Any]], None]
    description: str = ""


def canonical_json(value: Any) -> str:
    try:
        return json.dumps(
            value, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ContractError(f"value is not canonical JSON: {exc}") from exc


def _bounded_mapping(value: Mapping[str, Any], *, field_name: str, max_bytes: int) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise ContractError(f"{field_name} must be a mapping")
    # Round-trip both validates JSON compatibility and detaches caller-owned
    # mutable objects from the envelope's serialized representation.
    encoded = canonical_json(dict(value))
    if len(encoded.encode("utf-8")) > max_bytes:
        raise ContractError(f"{field_name} exceeds {max_bytes} bytes")
    return json.loads(encoded)


@dataclass(frozen=True)
class EventEnvelope:
    """Transport-neutral event envelope; payloads contain semantic data only."""

    event_id: str
    event_type: str
    schema_version: str
    occurred_at: float
    emitted_at: float
    producer: str
    correlation_id: str
    payload: Mapping[str, Any]
    provenance: Mapping[str, Any] = field(default_factory=dict)
    trace_id: str | None = None
    idempotency_key: str | None = None
    subject_id: str | None = None
    privacy_class: str = "internal"

    def validate(self, *, max_payload_bytes: int = 262_144,
                 max_provenance_bytes: int = 32_768) -> None:
        for name in ("event_id", "producer", "correlation_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ContractError(f"{name} is required")
        if not _EVENT_TYPE.fullmatch(self.event_type):
            raise ContractError("event_type must be a dotted lowercase identifier")
        if not _SCHEMA_VERSION.fullmatch(self.schema_version):
            raise ContractError("schema_version must use MAJOR.MINOR.PATCH")
        for name in ("occurred_at", "emitted_at"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ContractError(f"{name} must be a finite number")
            if not math.isfinite(float(value)) or value < 0:
                raise ContractError(f"{name} must be finite and non-negative")
        if self.emitted_at < self.occurred_at:
            raise ContractError("emitted_at cannot precede occurred_at")
        if self.privacy_class not in {"public", "internal", "confidential", "restricted"}:
            raise ContractError("unsupported privacy_class")
        _bounded_mapping(self.payload, field_name="payload", max_bytes=max_payload_bytes)
        _bounded_mapping(self.provenance, field_name="provenance", max_bytes=max_provenance_bytes)
        for name in ("trace_id", "idempotency_key", "subject_id"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ContractError(f"{name} must be null or a non-empty string")

    def to_dict(self) -> dict[str, Any]:
        self.validate()
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "schema_version": self.schema_version,
            "occurred_at": float(self.occurred_at),
            "emitted_at": float(self.emitted_at),
            "producer": self.producer,
            "correlation_id": self.correlation_id,
            "payload": _bounded_mapping(self.payload, field_name="payload", max_bytes=262_144),
            "provenance": _bounded_mapping(self.provenance, field_name="provenance", max_bytes=32_768),
            "trace_id": self.trace_id,
            "idempotency_key": self.idempotency_key,
            "subject_id": self.subject_id,
            "privacy_class": self.privacy_class,
        }

    def canonical_bytes(self) -> bytes:
        return canonical_json(self.to_dict()).encode("utf-8")

    @property
    def digest(self) -> str:
        return hashlib.sha256(self.canonical_bytes()).hexdigest()

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "EventEnvelope":
        if not isinstance(value, Mapping):
            raise ContractError("envelope must be a mapping")
        allowed = {
            "event_id", "event_type", "schema_version", "occurred_at", "emitted_at",
            "producer", "correlation_id", "payload", "provenance", "trace_id",
            "idempotency_key", "subject_id", "privacy_class",
        }
        unknown = set(value) - allowed
        if unknown:
            raise ContractError(f"unknown envelope fields: {sorted(unknown)}")
        required = {
            "event_id", "event_type", "schema_version", "occurred_at", "emitted_at",
            "producer", "correlation_id", "payload",
        }
        missing = required - set(value)
        if missing:
            raise ContractError(f"missing envelope fields: {sorted(missing)}")
        envelope = cls(**dict(value))
        envelope.validate()
        return envelope
