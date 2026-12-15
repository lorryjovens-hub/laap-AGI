from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SandboxPolicy:
    network_enabled: bool = False
    production_mutation: bool = False
    max_runtime_seconds: int = 300
    max_memory_mb: int = 4096
    max_output_bytes: int = 10_000_000

    def validate(self) -> None:
        if self.network_enabled:
            raise ValueError("network access must be explicitly isolated")
        if self.production_mutation:
            raise ValueError("production mutation is forbidden in research workers")
        if self.max_runtime_seconds <= 0 or self.max_memory_mb <= 0:
            raise ValueError("resource limits must be positive")
        if self.max_output_bytes <= 0:
            raise ValueError("output limit must be positive")
