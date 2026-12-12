from __future__ import annotations
import hashlib
import json
import time
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class AuditRecord:
    sequence: int
    timestamp: float
    event_type: str
    subject: str
    decision: str
    digest: str
    previous_digest: str

class AuditLog:
    """Tamper-evident append-only chain for security-relevant decisions."""
    def __init__(self): self.records: list[AuditRecord] = []

    def append(self, event_type: str, subject: str, decision: str) -> AuditRecord:
        previous = self.records[-1].digest if self.records else "0" * 64
        sequence = len(self.records) + 1
        timestamp = time.time()
        material = json.dumps({"sequence": sequence, "timestamp": timestamp,
            "event_type": event_type, "subject": subject, "decision": decision,
            "previous": previous}, sort_keys=True, separators=(",", ":")).encode()
        digest = hashlib.sha256(material).hexdigest()
        record = AuditRecord(sequence, timestamp, event_type, subject, decision, digest, previous)
        self.records.append(record)
        return record

    def verify(self) -> bool:
        previous = "0" * 64
        for record in self.records:
            material = json.dumps({"sequence": record.sequence, "timestamp": record.timestamp,
                "event_type": record.event_type, "subject": record.subject,
                "decision": record.decision, "previous": previous},
                sort_keys=True, separators=(",", ":")).encode()
            if hashlib.sha256(material).hexdigest() != record.digest or record.previous_digest != previous:
                return False
            previous = record.digest
        return True
