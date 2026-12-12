from __future__ import annotations
from dataclasses import dataclass


@dataclass(slots=True)
class ComputeDevice:
    device_id: str
    backend: str
    capabilities: tuple[str, ...] = ()


class ComputeAdapter:
    name = "reference"

    def discover(self) -> list[ComputeDevice]:
        return []

    def submit(self, operation: str, payload: dict) -> dict:
        raise NotImplementedError


class KudaAdapter(ComputeAdapter):
    name = "kuda"

    def __init__(self, backend=None):
        self.backend = backend

    def discover(self):
        if self.backend and hasattr(self.backend, "discover"):
            return list(self.backend.discover())
        return []

    def submit(self, operation: str, payload: dict):
        if not self.backend or not hasattr(self.backend, "submit"):
            raise RuntimeError("KUDA backend is not attached")
        return self.backend.submit(operation, payload)


class EwokOSAdapter:
    """Process/IPC/capability boundary; kernel details remain outside Cognitive OS."""

    name = "ewokos"

    def __init__(self, kernel=None):
        self.kernel = kernel

    def spawn(self, process_spec: dict):
        if not self.kernel or not hasattr(self.kernel, "spawn"):
            raise RuntimeError("EwokOS kernel is not attached")
        return self.kernel.spawn(process_spec)

    def ipc(self, message: dict):
        if not self.kernel or not hasattr(self.kernel, "ipc"):
            raise RuntimeError("EwokOS kernel is not attached")
        return self.kernel.ipc(message)

    def request_capability(self, capability: str):
        if not self.kernel or not hasattr(self.kernel, "request_capability"):
            raise RuntimeError("EwokOS kernel is not attached")
        return self.kernel.request_capability(capability)
