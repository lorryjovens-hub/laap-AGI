from __future__ import annotations
import hashlib, json, subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
lock_path=ROOT/"environment.lock"
data=json.loads(lock_path.read_text())
image=data["lean_image"]
subprocess.check_call(["docker","pull",image])
inspect=json.loads(subprocess.check_output(["docker","image","inspect",image],text=True))[0]
repo_digest=next((x for x in inspect.get("RepoDigests",[]) if x.startswith(image.split(":")[0]+"@sha256:")),None)
if not repo_digest: raise SystemExit("Docker did not expose an immutable repository digest")
digest=repo_digest.split("@sha256:",1)[1]
data["lean_image"]=image+"@sha256:"+digest
data["production_image_digest"]=digest
data["lake_manifest_sha256"]=hashlib.sha256((ROOT/"lake-manifest.json").read_bytes()).hexdigest()
data["toolchain_sha256"]=hashlib.sha256((ROOT/"lean-toolchain").read_bytes()).hexdigest()
canonical={k:data[k] for k in ("lean_image","lean_version","mathlib_revision","lean_source_sha256","production_image_digest","toolchain_sha256","lake_manifest_sha256")}
data["environment_hash"]=hashlib.sha256(json.dumps(canonical,sort_keys=True,separators=(",",":")).encode()).hexdigest()
lock_path.write_text(json.dumps(data,indent=2)+"\n")
print(json.dumps(data,indent=2))
