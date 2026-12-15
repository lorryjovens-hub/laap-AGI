from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import base64, json

@dataclass(frozen=True)
class EvidenceManifest:
    manifest_version: str
    bundle_id: str
    bundle_hash: str
    run_id: str
    environment_hashes: tuple[str,...]
    source_revisions: tuple[str,...]
    verifier_ids: tuple[str,...]
    def canonical_bytes(self):
        return json.dumps({
            "manifest_version":self.manifest_version,"bundle_id":self.bundle_id,"bundle_hash":self.bundle_hash,
            "run_id":self.run_id,"environment_hashes":sorted(self.environment_hashes),
            "source_revisions":sorted(self.source_revisions),"verifier_ids":sorted(self.verifier_ids)
        },sort_keys=True,separators=(",",":")).encode()
    @property
    def manifest_hash(self): return sha256(self.canonical_bytes()).hexdigest()

class HMACManifestSigner:
    algorithm="HMAC-SHA256"
    def __init__(self,secret:bytes):
        if not secret: raise ValueError("secret must not be empty")
        self._secret=secret
    def sign(self,payload:bytes):
        import hmac
        return base64.urlsafe_b64encode(hmac.new(self._secret,payload,sha256).digest()).decode()
    def verify(self,payload:bytes,signature:str):
        import hmac
        try: return hmac.compare_digest(hmac.new(self._secret,payload,sha256).digest(),base64.urlsafe_b64decode(signature.encode()))
        except (ValueError,TypeError): return False

@dataclass(frozen=True)
class SignedEvidenceManifest:
    manifest: EvidenceManifest
    algorithm: str
    signature: str
    @property
    def manifest_hash(self): return self.manifest.manifest_hash

def sign_manifest(manifest,signer): return SignedEvidenceManifest(manifest,signer.algorithm,signer.sign(manifest.canonical_bytes()))
def verify_manifest(signed,signer): return signer.verify(signed.manifest.canonical_bytes(),signed.signature)
