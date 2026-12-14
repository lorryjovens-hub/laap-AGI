from __future__ import annotations

from collections import deque
from dataclasses import dataclass, replace
from typing import Any, Callable, Mapping

from .models import ContractError, EventEnvelope

PayloadValidator = Callable[[Mapping[str, Any]], None]
PayloadUpcaster = Callable[[Mapping[str, Any]], Mapping[str, Any]]


@dataclass(frozen=True)
class EventContract:
    event_type: str
    schema_version: str
    validate_payload: PayloadValidator
    description: str = ""


class ContractRegistry:
    """Exact-version registry with explicit, auditable payload upcasters.

    No implicit "best effort" schema matching is performed. A consumer either
    validates the exact registered version or traverses an explicitly
    registered upcaster chain to a known target version.
    """

    def __init__(self) -> None:
        self._contracts: dict[tuple[str, str], EventContract] = {}
        self._upcasters: dict[tuple[str, str, str], PayloadUpcaster] = {}

    def register(self, contract: EventContract) -> None:
        key = (contract.event_type, contract.schema_version)
        if key in self._contracts:
            raise ContractError(f"contract already registered: {key}")
        self._contracts[key] = contract

    def register_upcaster(self, event_type: str, source_version: str,
                          target_version: str, upcaster: PayloadUpcaster) -> None:
        source = (event_type, source_version)
        target = (event_type, target_version)
        if source not in self._contracts or target not in self._contracts:
            raise ContractError("both source and target contracts must be registered first")
        edge = (event_type, source_version, target_version)
        if edge in self._upcasters:
            raise ContractError(f"upcaster already registered: {edge}")
        self._upcasters[edge] = upcaster

    def _path(self, event_type: str, source: str, target: str) -> list[tuple[str, str, str]]:
        queue = deque([(source, [])])
        visited = {source}
        while queue:
            version, path = queue.popleft()
            if version == target:
                return path
            for edge in sorted(self._upcasters):
                kind, from_version, to_version = edge
                if kind == event_type and from_version == version and to_version not in visited:
                    visited.add(to_version)
                    queue.append((to_version, path + [edge]))
        raise ContractError(
            f"no explicit upcaster path for {event_type} {source} -> {target}"
        )

    def normalize(self, envelope: EventEnvelope, *, target_version: str | None = None) -> EventEnvelope:
        envelope.validate()
        source_key = (envelope.event_type, envelope.schema_version)
        if source_key not in self._contracts:
            raise ContractError(f"unregistered event contract: {source_key}")
        target = target_version or envelope.schema_version
        target_key = (envelope.event_type, target)
        if target_key not in self._contracts:
            raise ContractError(f"unregistered target contract: {target_key}")
        payload: Mapping[str, Any] = envelope.payload
        for edge in self._path(envelope.event_type, envelope.schema_version, target):
            payload = self._upcasters[edge](dict(payload))
            if not isinstance(payload, Mapping):
                raise ContractError("upcaster must return a mapping")
        normalized = replace(envelope, schema_version=target, payload=dict(payload))
        normalized.validate()
        self._contracts[target_key].validate_payload(normalized.payload)
        return normalized

    def validate(self, envelope: EventEnvelope) -> EventEnvelope:
        normalized = self.normalize(envelope)
        self._contracts[(normalized.event_type, normalized.schema_version)].validate_payload(
            normalized.payload
        )
        return normalized

    def versions(self, event_type: str) -> tuple[str, ...]:
        return tuple(sorted(
            version for kind, version in self._contracts if kind == event_type
        ))
