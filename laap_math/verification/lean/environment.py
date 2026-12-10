from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import hashlib, json

@dataclass(frozen=True)
class LeanEnvironment:
    image: str
    lean_version: str
    mathlib_revision: str
    lean_source_sha256: str
    production_image_digest: str
    toolchain_sha256: str
    lake_manifest_sha256: str
    environment_hash: str

    @classmethod
    def from_lock(cls,path:str|Path)->"LeanEnvironment":
        data=json.loads(Path(path).read_text(encoding="utf-8"))
        required=("lean_image","lean_version","mathlib_revision","lean_source_sha256","toolchain_sha256",
                  "production_image_digest","lake_manifest_sha256","environment_hash")
        if any(not data.get(k) for k in required):
            raise ValueError("Lean production lock is incomplete; deployment must inject an immutable image digest and generated hashes")
        if "@sha256:" not in data["lean_image"]:
            raise ValueError("production Lean image must include @sha256:<digest>")
        digest=data["lean_image"].split("@sha256:",1)[1]
        if digest != data["production_image_digest"]:
            raise ValueError("Lean image digest does not match lock")
        return cls(data["lean_image"],data["lean_version"],data["mathlib_revision"],
                   data["lean_source_sha256"],data["production_image_digest"],data["toolchain_sha256"],
                   data["lake_manifest_sha256"],data["environment_hash"])

    @staticmethod
    def sha256(path:str|Path)->str:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
