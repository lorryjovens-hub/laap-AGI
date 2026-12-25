import tempfile
import unittest
from pathlib import Path

from laap_brain.csf_identity import IdentityAuthority, VerifiedIdentity
from laap_brain.csf_tenant_gateway import TenantAccess
from laap_brain.csf_stream import CsfJournal, VerifiedBody, StreamError
from laap_brain.csf_runtime import MemoryRevision


class Identity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.now = 1000
        # Synthetic verifier fixture only, never an actual government service.
        def provider(issuer):
            return lambda credential, nonce: VerifiedIdentity(issuer, credential, nonce, self.now)
        self.id = IdentityAuthority(self.root / "identity.db", subject_key=b"k" * 32,
            providers={"laap": provider("laap"), "national-fixture": provider("national-fixture")},
            clock=lambda: self.now)
        self.journals = {}
        self.contents = {}
        self.access = TenantAccess(self.id, self.journals.__getitem__,
            lambda a, d, rev, ref: self.contents.get((a.tenant_id, rev, ref)))

    def login(self, subject, issuer="laap"):
        nonce = self.id.challenge(issuer)
        a, s = self.id.complete(issuer, nonce, subject)
        with self.assertRaises(StreamError):
            self.id.complete(issuer, nonce, subject)
        return a, s

    def device(self, session, scopes=("csf.read", "memory.read")):
        account = self.id.account(session)
        if account not in self.journals:
            self.journal(account, "fixture")
        body, code = self.access.invite(session, list(scopes))
        d, t = self.id.redeem(code)
        self.assertEqual(d.body_id, body)
        with self.assertRaises(StreamError):
            self.id.redeem(code)
        return d, t

    def journal(self, account, content):
        j = CsfJournal(self.root / (account.tenant_id + ".db"), account.account_id,
                       account.brain_id)
        self.journals[account] = j
        self.contents[(account.tenant_id, 1, "m1")] = content
        MemoryRevision(j).record("memory-commit", 0, ["m1"])
        j.publish(VerifiedBody(account.account_id, account.brain_id, "coordinator"),
                  event_id="e1", expected_seq=0, phase="idle", memory_revision=1,
                  state={}, memory_refs=["m1"], task_refs=[])
        return j

    def test_link_explicit_and_unique(self):
        a, s = self.login("primary")
        b, bs = self.login("other")
        with self.assertRaises(StreamError):
            self.id.challenge("national-fixture", session=s)
        n = self.id.challenge("national-fixture", session=s, consent=True)
        with self.assertRaises(StreamError):
            self.id.complete("national-fixture", n, "opaque-id", session=bs)
        self.assertEqual(self.id.complete("national-fixture", n, "opaque-id", session=s),
                         (a, None))
        self.assertEqual(self.login("opaque-id", "national-fixture")[0], a)
        n = self.id.challenge("national-fixture", session=bs, consent=True)
        with self.assertRaises(StreamError):
            self.id.complete("national-fixture", n, "opaque-id", session=bs)
        self.assertEqual(self.id.account(bs), b)

    def test_same_memory_cross_tenant_scope_and_revocation(self):
        a, s = self.login("alice")
        b, bs = self.login("bob")
        ja, jb = self.journal(a, "Alice-only"), self.journal(b, "Bob-only")
        pc, pt = self.device(s)
        phone, ph = self.device(s)
        _, bt = self.device(bs)
        self.assertEqual(self.access.resolve(pt, epoch=ja.epoch, revision=1,
                                             reference="m1"), "Alice-only")
        self.assertEqual(self.access.resolve(ph, epoch=ja.epoch, revision=1,
                                             reference="m1"), "Alice-only")
        self.assertEqual(self.access.resolve(bt, epoch=jb.epoch, revision=1,
                                             reference="m1"), "Bob-only")
        self.assertEqual(self.access.binding(ph)["epoch"], ja.epoch)
        self.assertEqual(self.access.read(ph, epoch=ja.epoch)["head"], 1)
        with self.assertRaises(StreamError):
            self.access.read(bt, epoch=ja.epoch)
        with self.assertRaises(StreamError):
            self.access.resolve(bt, epoch=ja.epoch, revision=1, reference="m1")
        _, ro = self.device(s, ("csf.read",))
        with self.assertRaises(StreamError):
            self.access.resolve(ro, epoch=ja.epoch, revision=1, reference="m1")
        with self.assertRaises(StreamError):
            self.id.revoke(bs, phone.body_id)
        self.id.revoke(s, phone.body_id)
        with self.assertRaises(StreamError):
            self.access.read(ph, epoch=ja.epoch)
        self.assertEqual(self.access.read(pt, epoch=ja.epoch)["head"], 1)
        with self.assertRaises(StreamError):
            self.access.read(s, epoch=ja.epoch)

    def test_expiry_and_revocation(self):
        a, s = self.login("alice")
        _, code = self.id.invite(s, ["csf.read"], epoch="testepoch", ttl=2)
        self.now += 3
        with self.assertRaises(StreamError):
            self.id.redeem(code)
        _, code2 = self.id.invite(s, ["csf.read"], epoch="testepoch")
        _, token = self.device(s)
        self.id.logout(s)
        with self.assertRaises(StreamError):
            self.id.redeem(code2)
        self.assertEqual(self.id.verify_device(token, "csf.read").account, a)
        self.id.disable(a.account_id)
        with self.assertRaises(StreamError):
            self.id.verify_device(token, "csf.read")
        with self.assertRaises(StreamError):
            self.login("alice")

    def test_misconfigured_tenant_registry_fails_closed(self):
        a, s = self.login("alice")
        b, _ = self.login("bob")
        jb = self.journal(b, "Bob-only")
        _, token = self.device(s)
        self.journals[a] = jb
        with self.assertRaises(StreamError):
            self.access.read(token, epoch=jb.epoch)

    def test_untrusted_provider_result_and_stale_session(self):
        nonce = self.id.challenge("laap")
        self.id._providers["laap"] = lambda credential, nonce: {"sub": "forged"}
        with self.assertRaises(StreamError):
            self.id.complete("laap", nonce, "forged")
        self.id._providers["laap"] = lambda c, n: VerifiedIdentity("laap", c, n, self.now)
        stale = self.id.challenge("laap")
        self.id._providers["laap"] = lambda c, n: VerifiedIdentity("laap", c, n, self.now - 301)
        with self.assertRaises(StreamError):
            self.id.complete("laap", stale, "alice")
        self.id._providers["laap"] = lambda c, n: VerifiedIdentity("laap", c, n, self.now)
        _, s = self.login("alice")
        self.now += 301
        with self.assertRaisesRegex(StreamError, "^unauthorized$"):
            self.id.invite(s, ["csf.read"], epoch="testepoch")

    def test_epoch_change_requires_new_enrollment(self):
        a, s = self.login("alice")
        j = self.journal(a, "Alice-only")
        _, token = self.device(s)
        replacement = CsfJournal(self.root / "replacement.db", a.account_id, a.brain_id)
        self.journals[a] = replacement
        with self.assertRaises(StreamError):
            self.access.binding(token)
        with self.assertRaises(StreamError):
            self.access.read(token, epoch=replacement.epoch)
        _, new_token = self.device(s)
        self.assertEqual(self.access.binding(new_token)["epoch"], replacement.epoch)


from aiohttp.test_utils import AioHTTPTestCase
from laap_brain.csf_tenant_gateway import create_identity_app


class IdentityHTTP(AioHTTPTestCase):
    async def get_application(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.identity = IdentityAuthority(self.root / "identity.db",
            subject_key=b"t" * 32, providers={"fixture": lambda c, n:
                VerifiedIdentity("fixture", c, n, 1000)}, clock=lambda: 1000)
        self.journals = {}
        self.access = TenantAccess(self.identity, self.journals.__getitem__,
            lambda a, d, rev, ref: {"tenant": a.tenant_id, "text": "fixture"})
        return create_identity_app(self.identity, self.access)

    async def test_http_scoped_registration_memory_and_revoke(self):
        r = await self.client.post("/v1/identity/challenge",
            json={"issuer": "fixture", "link": False, "consent": False})
        self.assertEqual(r.status, 200)
        nonce = (await r.json())["nonce"]
        r = await self.client.post("/v1/identity/complete", json={
            "issuer": "fixture", "nonce": nonce, "credential": "opaque-fixture", "link": False})
        self.assertEqual(r.status, 200)
        self.assertEqual(r.headers["Cache-Control"], "private, no-store")
        login = await r.json()
        a = self.identity.account(login["session"])
        session = {"Authorization": "Bearer " + login["session"]}
        j = CsfJournal(self.root / "tenant.db", a.account_id, a.brain_id)
        self.journals[a] = j
        MemoryRevision(j).record("commit", 0, ["m1"])
        r = await self.client.post("/v1/devices/invite", headers=session,
            json={"scopes": ["csf.read", "memory.read"]})
        self.assertEqual(r.status, 200)
        invitation = await r.json()
        r = await self.client.post("/v1/devices/redeem",
            json={"enrollment_code": invitation["enrollment_code"]})
        self.assertEqual(r.status, 200)
        device = await r.json()
        bearer = {"Authorization": "Bearer " + device["token"]}
        r = await self.client.get("/v1/csf/binding", headers=bearer)
        self.assertEqual((await r.json())["epoch"], j.epoch)
        r = await self.client.post("/v1/memory/resolve", headers=bearer,
            json={"epoch": j.epoch, "revision": 1, "reference": "m1"})
        self.assertEqual(r.status, 200)
        self.assertEqual((await r.json())["memory"]["tenant"], a.tenant_id)
        r = await self.client.post("/v1/memory/resolve", headers=bearer,
            json={"epoch": j.epoch, "revision": 1, "reference": "m1", "tenant_id": "other"})
        self.assertEqual(r.status, 400)
        r = await self.client.post("/v1/devices/invite", headers=bearer,
            json={"scopes": ["csf.read"]})
        self.assertEqual(r.status, 401)
        r = await self.client.post("/v1/devices/revoke", headers=session,
            json={"body_id": device["body_id"]})
        self.assertEqual(r.status, 200)
        r = await self.client.post("/v1/memory/resolve", headers=bearer,
            json={"epoch": j.epoch, "revision": 1, "reference": "m1"})
        self.assertEqual(r.status, 401)
