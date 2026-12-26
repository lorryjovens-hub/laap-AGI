from __future__ import annotations
import hashlib, json, os, re, subprocess, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LOCK=json.loads((ROOT/"environment.lock").read_text())
manifest=(ROOT/"lake-manifest.json").read_bytes()
toolchain=(ROOT/"lean-toolchain").read_bytes()
if hashlib.sha256(manifest).hexdigest()!=LOCK["lake_manifest_sha256"]:
    raise SystemExit("lake-manifest.json hash mismatch")
if hashlib.sha256(toolchain).hexdigest()!=LOCK["toolchain_sha256"]:
    raise SystemExit("lean-toolchain hash mismatch")
if LOCK["lean_version"]!="4.36.0":
    raise SystemExit("unexpected Lean version")
if LOCK["mathlib_revision"]!="fc4f59e577feb1a4956671bc04ac18aaaf8cd842":
    raise SystemExit("unexpected Mathlib revision")
image=os.getenv("LAAP_LEAN_IMAGE",LOCK["lean_image"])
if "@sha256:" not in image:
    raise SystemExit("production verification requires LAAP_LEAN_IMAGE=image@sha256:digest")
digest=image.split("@sha256:",1)[1]
expected=LOCK.get("production_image_digest")
if expected and digest!=expected:
    raise SystemExit("image digest mismatch")
print("Lean environment metadata validated.")
