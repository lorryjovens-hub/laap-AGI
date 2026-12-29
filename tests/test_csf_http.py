import tempfile
from pathlib import Path
from aiohttp.test_utils import AioHTTPTestCase

from laap_brain.csf_stream import CsfJournal, VerifiedBody, StreamError
from laap_brain.csf_http import create_read_app
from laap_brain.csf_client import Cursor, accept_page


class CsfHttpTest(AioHTTPTestCase):
    async def get_application(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.journal = CsfJournal(Path(self.tmp.name) / "frames.db", "owner", "brain")
        self.pc = VerifiedBody("owner", "brain", "pc")
        self.phone = VerifiedBody("owner", "brain", "phone")
        self.journal.publish(self.pc, event_id="one", expected_seq=0, phase="thinking",
                             memory_revision=1, state={"curiosity": 0.4},
                             memory_refs=["m1"], task_refs=["t1"])
        return create_read_app(self.journal, lambda r: self.phone if r.headers.get("Authorization") == "Bearer synthetic-test" else None)

    async def test_read_and_no_dispatch(self):
        body = {"epoch": self.journal.epoch, "after_seq": 0, "limit": 1}
        r = await self.client.post("/v1/csf/read", json=body)
        self.assertEqual(r.status, 401)
        headers = {"Authorization": "Bearer synthetic-test"}
        r = await self.client.post("/v1/csf/read", json=body, headers=headers)
        self.assertEqual(r.status, 200)
        page = await r.json()
        old = Cursor("brain", self.journal.epoch)
        new = accept_page(old, page)
        self.assertEqual(new.seq, 1)
        self.assertFalse(page["shouldDispatchAction"])
        r = await self.client.post("/v1/csf/read", json={**body, "after_seq": 1}, headers=headers)
        self.assertEqual(accept_page(new, await r.json()), new)
        with self.assertRaises(StreamError):
            accept_page(old, {**page, "shouldDispatchAction": True})
        r = await self.client.post("/v1/csf/read", json={**body, "owner_id": "other"}, headers=headers)
        self.assertEqual(r.status, 400)
        r = await self.client.post("/v1/csf/publish", json=body, headers=headers)
        self.assertEqual(r.status, 404)
