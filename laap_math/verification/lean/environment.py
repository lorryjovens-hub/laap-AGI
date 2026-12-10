from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import hashlib, json

@dataclass(frozen=True)
class LeanEnvironment:
    image: str
    image_digest: str
    lean_version: str
    mathlib_revision: str
    lake_manifest_sha256: str
    environment_hash: str

    @classmethod
    def from_lock(cls,path:str|Path)->"LeanEnvironment":
        data=json.loads(Path(path).read_text(encoding="utf-8"))
        required=("lean_image","lean_image_digest","lean_version","mathlib_revision",
                  "lake_manifest_sha256","environment_hash")
        if any(not data.get(k) for k in required):
            raise ValueError("Lean environment lock is incomplete")
        if "@" not in data["lean_image"]:
            raise ValueError("production Lean image must be immutable")
        return cls(data["lean_image"],data["lean_image_digest"],data["lean_version"],
                   data["mathlib_revision"],data["lake_manifest_sha256"],data["environment_hash"])

    def verify_manifest(self,manifest:bytes)->bool:
        return hashlib.sha256(manifest).hexdigest()==self.lake_manifest_sha256
