from __future__ import annotations
from time import time
from uuid import uuid4
from .models import Event


class LNPCodec:
    VERSION = "lnp/v0"

    @staticmethod
    def encode(event: Event) -> dict:
        return {
            "message_id": event.event_id,
            "message_type": event.event_type,
            "protocol_version": LNPCodec.VERSION,
            "timestamp": event.timestamp,
            "source": event.source,
            "life_id": event.life_id,
            "sequence": event.sequence,
            "payload": event.payload,
            "provenance": event.provenance,
        }

    @staticmethod
    def new(message_type, source, payload, life_id=None, body_id=None, sequence=0):
        return {
            "message_id": str(uuid4()),
            "message_type": message_type,
            "protocol_version": LNPCodec.VERSION,
            "timestamp": time(),
            "source": source,
            "target": body_id,
            "life_id": life_id,
            "body_id": body_id,
            "sequence": sequence,
            "payload": payload,
        }
