import json
from pathlib import Path
import hashlib

def test_lean_baseline_is_pinned():
    root=Path("formal/lean")
    lock=json.loads((root/"environment.lock").read_text())
    manifest=(root/"lake-manifest.json").read_bytes()
    assert lock["lean_version"]=="4.36.0"
    assert lock["mathlib_revision"]=="fc4f59e577feb1a4956671bc04ac18aaaf8cd842"
    assert hashlib.sha256(manifest).hexdigest()==lock["lake_manifest_sha256"]

def test_production_runtime_rejects_bootstrap_lock():
    lock=json.loads(Path("formal/lean/environment.lock").read_text())
    assert lock["production_image_digest"]==""
    assert lock["environment_hash"]==""
    # The bootstrap lock is intentionally not a production credential.
    # Deployment materializes these values from the actual image digest.
