"""Local contract coverage. HTTP is stubbed; no real account or network."""
import json
import tempfile
import unittest
from pathlib import Path
from email.message import Message
from unittest.mock import patch

from laap_brain.csf_identity import IdentityAuthority
from laap_brain.csf_laap_provider import LAAPGrantProvider, ISSUER, AUDIENCE, REDEEM_URL
from laap_brain.csf_stream import StreamError

KEY = "synthetic-key-only-xxxxxxxxxxxxxx"
CODE = "c" * 43
NONCE = "n" * 43
NOW = 1800000000


def claim(nonce=NONCE, subject="official-opaque-account", **kw):
    return dict(issuer=ISSUER, audience=AUDIENCE, subject=subject,
                nonce=nonce, authenticated_at=NOW, **kw)


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.provider = LAAPGrantProvider(KEY, clock=lambda: NOW)

    def test_verified_identity_uses_official_subject_and_auth_time(self):
        with patch.object(self.provider, "_post", return_value=claim()):
            v = self.provider(CODE, NONCE)
        self.assertEqual((v.issuer, v.subject, v.nonce, v.authenticated_at),
                         (ISSUER, "official-opaque-account", NONCE, NOW))

    def test_rejects_wrong_issuer_audience_nonce_stale_or_custom_tenant(self):
        for key, value in [("issuer","https://wrong.invalid"),("audience","other"),("nonce","other"),
                           ("authenticated_at",NOW-301),("authenticated_at",NOW+1),
                           ("authenticated_at",True),("subject",""),("subject","usermail@example.invalid"),("tenant_id","untrusted")]:
            bad = claim()
            bad[key] = value
            with self.subTest(key=key,value=value), patch.object(self.provider, "_post", return_value=bad):
                with self.assertRaisesRegex(StreamError,"^identity_unverified$"):
                    self.provider(CODE, NONCE)

    def test_no_credential_in_url_and_fixed_destination(self):
        class Response:
            status=200
            headers=Message()
            headers["Content-Type"]="application/json"
            def geturl(self): return REDEEM_URL
            def read(self,n): return json.dumps(claim()).encode()
            def __enter__(self): return self
            def __exit__(self,*args): pass
        class Opener:
            def open(self,req,timeout):
                assert req.full_url==REDEEM_URL
                assert req.get_method()=="POST"
                assert req.get_header("Authorization")=="Bearer "+KEY
                assert json.loads(req.data)=={"code":CODE,"nonce":NONCE,"audience":AUDIENCE}
                assert timeout==5
                return Response()
        with patch("urllib.request.build_opener",return_value=Opener()):
            self.assertEqual(self.provider(CODE, NONCE).subject,"official-opaque-account")

    def test_provider_failure_and_bad_credential_fail_closed(self):
        with patch.object(self.provider,"_post",side_effect=RuntimeError("synthetic secret body")):
            with self.assertRaisesRegex(StreamError,"^identity_unverified$"):
                self.provider(CODE,NONCE)
        with patch.object(self.provider,"_post") as post:
            with self.assertRaises(StreamError): self.provider("short",NONCE)
            post.assert_not_called()

    def test_same_official_account_maps_to_same_tenant_without_new_password(self):
        with tempfile.TemporaryDirectory() as d:
            authority=IdentityAuthority(Path(d)/"id.sqlite3",subject_key=b"k"*32,
                                      providers={ISSUER:self.provider},clock=lambda:NOW)
            with patch.object(self.provider,"_post",side_effect=lambda code,nonce:claim(nonce=nonce)):
                a1,_=authority.complete(ISSUER,authority.challenge(ISSUER),CODE)
                a2,_=authority.complete(ISSUER,authority.challenge(ISSUER),"d"*43)
            self.assertEqual((a1.account_id,a1.tenant_id,a1.brain_id),(a2.account_id,a2.tenant_id,a2.brain_id))
            with patch.object(self.provider,"_post",side_effect=lambda code,nonce:claim(nonce=nonce,subject="different-official-account")):
                b,_=authority.complete(ISSUER,authority.challenge(ISSUER),"e"*43)
            self.assertNotEqual(a1.tenant_id,b.tenant_id)

    def test_official_identity_to_scoped_device_and_cross_tenant_revoke(self):
        with tempfile.TemporaryDirectory() as d:
            authority=IdentityAuthority(Path(d)/"id.sqlite3",subject_key=b"k"*32,
                                        providers={ISSUER:self.provider},clock=lambda:NOW)
            with patch.object(self.provider,"_post",side_effect=lambda code,nonce:claim(nonce=nonce)):
                a,session=authority.complete(ISSUER,authority.challenge(ISSUER),CODE)
            body,invite=authority.invite(session,["csf.read"],epoch="testepoch")
            dev,device_token=authority.redeem(invite)
            self.assertEqual(dev.account.tenant_id,a.tenant_id)
            self.assertEqual(authority.verify_device(device_token,"csf.read").body_id,body)
            with self.assertRaises(StreamError):
                authority.verify_device(device_token,"memory.read")
            with patch.object(self.provider,"_post",side_effect=lambda code,nonce:claim(nonce=nonce,subject="other")):
                _,other=authority.complete(ISSUER,authority.challenge(ISSUER),"d"*43)
            with self.assertRaises(StreamError):
                authority.revoke(other,body)
            authority.revoke(session,body)
            with self.assertRaises(StreamError):
                authority.verify_device(device_token,"csf.read")

if __name__=="__main__":
    unittest.main()
