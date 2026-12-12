from __future__ import annotations
from dataclasses import dataclass, field
from .registry import BodyRegistry


@dataclass(slots=True, frozen=True)
class Capability:
    name: str
    risk: str = "low"
    input_schema: dict = field(default_factory=dict)
    output_schema: dict = field(default_factory=dict)
    domains: tuple[str, ...] = ()


class CapabilityGraph:
    """Capability-centric routing: plans target capabilities, not device IDs."""

    def __init__(self, bodies: BodyRegistry):
        self.bodies = bodies
        self._catalog: dict[str, Capability] = {}

    def register(self, capability: Capability) -> None:
        self._catalog[capability.name] = capability

    def get(self, name: str) -> Capability:
        return self._catalog[name]

    def providers(self, name: str):
        return self.bodies.find_capability(name)

    def route(self, name: str, preferred_body: str | None = None):
        providers = self.providers(name)
        if preferred_body:
            for body in providers:
                if body.body_id == preferred_body:
                    return body
        return providers[0] if providers else None
