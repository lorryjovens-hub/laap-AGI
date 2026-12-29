import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from laap_brain.csf_stream import CsfJournal, VerifiedBody, StreamError
from laap_brain.csf_authority import BodyAuthority
from laap_brain.csf_runtime import MemoryRevision, CognitivePublisher
from laap_brain.csf_agency import Agency
from laap_brain.csf_migration import freeze_and_backup, activate_offline_backup
from laap_brain.csf_checkpoint import Checkpoint
from laap_brain.csf_client import Cursor
from laap_brain.csf_gateway import create_gateway
from aiohttp.test_utils import AioHTTPTestCase


class Lifecycle(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.j = CsfJournal(self.root / "source.db", "owner", "brain")
        self.pc = VerifiedBody("owner", "brain", "pc")
        self.phone = VerifiedBody("owner", "brain", "phone")
        self.now = 1000
        self.auth = BodyAuthority(self.j, lambda: self.now)
        self.memory = MemoryRevision(self.j)
        self.agency = Agency(self.j, lambda: self.now)

    def test_rotation_expiry_and_revocation(self):
        a = self.auth.provision(self.phone, 10)
        self.assertEqual(self.auth.verify("Bearer " + a.token), self.phone)
        b = self.auth.provision(self.phone, 10)
        self.assertIsNone(self.auth.verify("Bearer " + a.token))
        self.now += 10
        self.assertIsNone(self.auth.verify("Bearer " + b.token))
        c = self.auth.provision(self.phone, 10)
        self.auth.revoke(self.phone)
        self.assertIsNone(self.auth.verify("Bearer " + c.token))
        with self.assertRaises(StreamError):
            self.auth.provision(VerifiedBody("other", "brain", "phone"))

    def test_memory_publisher_checkpoint(self):
        view = self.memory.record("commit-1", 0, ["m1"])
        self.assertEqual(view, self.memory.record("commit-1", 0, ["m1"]))
        with self.assertRaises(StreamError):
            self.memory.record("commit-1", 0, ["other"])
        bus = SimpleNamespace(snapshot=lambda: SimpleNamespace(self_presence=0.7, curiosity=0.5))
        p = CognitivePublisher(self.j, self.pc, bus, self.memory.current)
        p.publish(event_id="evt1", expected_seq=0, phase="thinking", task_refs=["t1"])
        initial = Cursor("brain", self.j.epoch)
        c = Checkpoint(self.root / "phone.json", initial)
        page = self.j.read(self.phone, epoch=self.j.epoch)
        new, frame = c.apply(initial, page)
        self.assertEqual((new.seq, new.memory_revision), (1, 1))
        self.assertEqual(Checkpoint(self.root / "phone.json", initial).load(), (new, frame))
        with self.assertRaises(StreamError):
            c.apply(initial, page)
        self.assertFalse(frame["shouldDispatchAction"])

    def test_lease_no_double_begin_or_expired_takeover(self):
        with self.assertRaises(StreamError):
            self.agency.grant(self.pc, "t1")
        lease = self.agency.grant(self.pc, "t1", ttl=2, approved=True)
        with self.assertRaises(StreamError):
            self.agency.begin(self.phone, lease)
        self.agency.begin(self.pc, lease)
        with self.assertRaises(StreamError):
            self.agency.begin(self.pc, lease)
        self.now += 3
        with self.assertRaises(StreamError):
            self.agency.grant(self.phone, "t1", approved=True)
        with self.assertRaises(StreamError):
            freeze_and_backup(self.j, self.root / "blocked.db", quiesced=True)
        self.agency.finish(self.pc, lease, "receipt1", "completed")
        self.agency.finish(self.pc, lease, "receipt1", "completed")
        with self.assertRaises(StreamError):
            self.agency.finish(self.pc, lease, "other", "completed")

    def test_migrate_frozen_source_and_rebind(self):
        pair = self.auth.provision(self.phone)
        self.j.publish(self.pc, event_id="e1", expected_seq=0, phase="idle",
                       memory_revision=0, state={}, memory_refs=[], task_refs=[])
        path = freeze_and_backup(self.j, self.root / "destination.db", quiesced=True)
        self.assertIsNone(self.auth.verify("Bearer " + pair.token))
        with self.assertRaises(StreamError):
            self.j.read(self.phone, epoch=self.j.epoch)
        with self.assertRaises(StreamError):
            activate_offline_backup(path, "owner", "brain")
        target = activate_offline_backup(path, "owner", "brain", old_host_fenced=True)
        self.assertNotEqual(target.epoch, self.j.epoch)
        with self.assertRaises(StreamError):
            target.read(self.phone, epoch=self.j.epoch)
        self.assertEqual(target.read(self.phone, epoch=target.epoch)["head"], 1)
        self.assertIsNone(BodyAuthority(target).verify("Bearer " + pair.token))
        with self.assertRaises(StreamError):
            activate_offline_backup(path, "owner", "brain", old_host_fenced=True)


class GatewayTest(AioHTTPTestCase):
    async def get_application(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.j = CsfJournal(Path(tmp.name) / "csf.db", "owner", "brain")
        self.claim = VerifiedBody("owner", "brain", "phone")
        self.auth = BodyAuthority(self.j)
        self.pair = self.auth.provision(self.claim)
        return create_gateway(self.j, self.auth)

    async def test_subscription_and_revocation(self):
        headers = {"Authorization": "Bearer " + self.pair.token}
        body = {"epoch": self.j.epoch, "after_seq": 0, "limit": 32, "wait_ms": 0}
        r = await self.client.post("/v1/csf/subscribe", json=body, headers=headers)
        self.assertEqual(r.status, 200)
        self.assertFalse((await r.json())["shouldDispatchAction"])
        self.auth.revoke(self.claim)
        r = await self.client.post("/v1/csf/subscribe", json=body, headers=headers)
        self.assertEqual(r.status, 401)
