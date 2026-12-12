from __future__ import annotations
from dataclasses import dataclass, field
import time
import uuid


@dataclass(slots=True)
class FabricMessage:
    message_type: str
    source: str
    payload: dict
    target: str | None = None
    life_id: str | None = None
    body_id: str | None = None
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = field(default_factory=time.time)
    sequence: int = 0
    trace_id: str = field(default_factory=lambda: str(uuid.uuid4()))


class InMemoryNeuralFabric:
    """Deterministic local fabric used by tests and offline bodies."""

    def __init__(self):
        self._queues: dict[str, list[FabricMessage]] = {}
        self._sequence = 0

    def publish(self, message: FabricMessage):
        self._sequence += 1
        message.sequence = self._sequence
        key = message.target or "*"
        self._queues.setdefault(key, []).append(message)
        return message

    def consume(self, target: str, limit=100):
        items = self._queues.get(target, [])[:limit]
        self._queues[target] = self._queues.get(target, [])[len(items):]
        return items

    def pending(self, target: str):
        return len(self._queues.get(target, []))
