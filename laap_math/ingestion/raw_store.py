"""Content-addressed raw artifact storage."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import json, os
from hashlib import sha256

@dataclass(frozen=True)
class RawArtifact:
    artifact_hash: str
    source_id: str
    source_uri: str
    source_revision: str
    retrieved_at: str
    media_type: str
    size_bytes: int
    path: str

class FileRawArtifactStore:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def put(self, source_id: str, source_uri: str, source_revision: str,
            body: bytes, media_type: str = "application/octet-stream") -> RawArtifact:
        digest = sha256(body).hexdigest()
        bucket = self.root / digest[:2] / digest[2:4]
        bucket.mkdir(parents=True, exist_ok=True)
        data_path = bucket / digest
        meta_path = bucket / (digest + ".json")
        if not data_path.exists():
            tmp = data_path.with_suffix(".tmp")
            tmp.write_bytes(body)
            os.replace(tmp, data_path)
        retrieved = datetime.now(timezone.utc).isoformat()
        meta = {"artifact_hash": digest, "source_id": source_id, "source_uri": source_uri,
                "source_revision": source_revision, "retrieved_at": retrieved,
                "media_type": media_type, "size_bytes": len(body), "path": str(data_path)}
        if not meta_path.exists():
            tmp = meta_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(meta, ensure_ascii=False, sort_keys=True), encoding="utf-8")
            os.replace(tmp, meta_path)
        return RawArtifact(**meta)
