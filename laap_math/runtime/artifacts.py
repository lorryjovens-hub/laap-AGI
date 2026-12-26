from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import json
import mimetypes
import sqlite3


@dataclass(frozen=True)
class Artifact:
    artifact_id: str
    content_sha256: str
    size_bytes: int
    mime_type: str
    storage_uri: str
    provenance: dict


class ContentAddressedArtifactStore:
    """Local content-addressed artifact store; object storage can implement the same contract."""

    def __init__(self, db: sqlite3.Connection, root: str = "data/mug_artifacts"):
        self.db = db
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def put_bytes(self, data: bytes, provenance: dict, mime_type: str | None = None) -> Artifact:
        digest = hashlib.sha256(data).hexdigest()
        target = self.root / digest[:2] / digest[2:4] / digest
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.write_bytes(data)
        artifact_id = f"artifact:{digest}"
        mime = mime_type or mimetypes.guess_type("artifact.bin")[0] or "application/octet-stream"
        self.db.execute(
            """INSERT OR IGNORE INTO mug_research_artifacts
            (artifact_id,content_sha256,size_bytes,mime_type,storage_uri,provenance_json)
            VALUES (?,?,?,?,?,?)""",
            (artifact_id, digest, len(data), mime, str(target), json.dumps(provenance, sort_keys=True)),
        )
        self.db.commit()
        return Artifact(artifact_id, digest, len(data), mime, str(target), provenance)
