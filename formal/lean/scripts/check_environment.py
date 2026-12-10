from __future__ import annotations
import hashlib, json, os, re, subprocess, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LOCK=json.loads((ROOT/"environment.lock").read_text())
required=["lean_image_digest","lean_version","mathlib_revision","lake_manifest_sha256","environment_hash"]
missing=[k for k in required if not LOCK.get(k) or "REPLACE_" in str(LOCK.get(k)) or "PIN_EXACT" in str(LOCK.get(k)) or "GENERATED_" in str(LOCK.get(k))]
if missing:
    print("environment.lock is not production-pinned:", ", ".join(missing)); sys.exit(2)

manifest_hash=hashlib.sha256((ROOT/"lake-manifest.json").read_bytes()).hexdigest()
if manifest_hash != LOCK["lake_manifest_sha256"]:
    print("lake-manifest.json hash mismatch"); sys.exit(3)

image=os.getenv("LAAP_LEAN_IMAGE",LOCK["lean_image"])
if "@sha256:" not in image:
    print("LAAP_LEAN_IMAGE must use an immutable digest"); sys.exit(4)

expected=LOCK["lean_image_digest"]
actual=image.split("@sha256:",1)[1]
if actual != expected:
    print("Lean image digest mismatch"); sys.exit(5)

print("Lean production environment metadata is internally consistent.")
