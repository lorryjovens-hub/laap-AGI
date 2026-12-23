import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from laap_brain.csf_stream import CsfJournal, VerifiedBody, StreamError
from laap_brain.csf_authority import BodyAuthority
from laap_brain.csf_runtime import MemoryRevision, CognitivePublisher
from laap_brain.csf_agency import Agency, ExecutionEvidence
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
        with self.assertRaises(StreamError):
            self.agency.finish(self.pc, lease, "receipt1", "completed")
        e = ExecutionEvidence("owner", "brain", self.j.epoch, "t1", "pc", 1,
                              "receipt1", "a" * 64)
        # Fixture simulates a trusted independent receipt lookup, not live hardware.
        self.agency.evidence_verifier = lambda candidate: candidate == e
        self.assertEqual(self.agency.stage_completion(self.pc, lease, e), "verifying")
        self.assertEqual(self.agency.task_state(self.pc, "t1")["state"], "Verifying")
        def publish_completed(task_refs):
            return self.j.publish(self.pc, event_id="done1", expected_seq=0,
                                  phase="completed", memory_revision=0, state={},
                                  memory_refs=[], task_refs=task_refs)
        with self.assertRaises(StreamError):
            publish_completed(["t1"])
        with self.assertRaises(StreamError):
            freeze_and_backup(self.j, self.root / "blocked2.db", quiesced=True)
        self.assertEqual(self.agency.verify_completion(self.pc, lease, e), "completed")
        self.assertEqual(self.agency.verify_completion(self.pc, lease, e), "completed")
        self.assertEqual(self.agency.task_state(self.pc, "t1")["evidence_ref"], "receipt1")
        with self.assertRaises(StreamError):
            publish_completed([])
        with self.assertRaises(StreamError):
            publish_completed(["t1", "unknown"])
        self.assertEqual(publish_completed(["t1"])["phase"], "completed")
        self.assertFalse(publish_completed(["t1"])["shouldDispatchAction"])
        with self.assertRaises(StreamError):
            self.agency.finish(self.pc, lease, "other", "completed")

    def test_unverified_receipt_and_scope(self):
        lease = self.agency.grant(self.pc, "t2", approved=True)
        self.agency.begin(self.pc, lease)
        e = ExecutionEvidence("owner", "brain", self.j.epoch, "t2", "pc", 1,
                              "receipt2", "b" * 64)
        with self.assertRaises(StreamError):
            self.agency.stage_completion(self.phone, lease, e)
        self.assertEqual(self.agency.verify_completion(self.pc, lease, e), "unconfirmed")
        self.assertEqual(self.agency.task_state(self.pc, "t2")["state"], "Unconfirmed")
        self.assertIsNone(self.agency.task_state(self.pc, "t2")["evidence_ref"])
        self.agency.evidence_verifier = lambda _: True
        self.assertEqual(self.agency.verify_completion(self.pc, lease, e), "unconfirmed")
        with self.assertRaises(StreamError):
            self.agency.begin(self.pc, lease)
        lease2 = self.agency.grant(self.pc, "t3", approved=True)
        self.agency.begin(self.pc, lease2)
        replay = ExecutionEvidence("owner", "brain", self.j.epoch, "t3", "pc", 1,
                                   "receipt2", "b" * 64)
        with self.assertRaises(StreamError):
            self.agency.stage_completion(self.pc, lease2, replay)

    def test_verification_interrupted_and_no_dispatch(self):
        lease = self.agency.grant(self.pc, "t4", approved=True)
        self.assertEqual(self.agency.task_state(self.pc, "t4")["state"], "Planned")
        self.agency.begin(self.pc, lease)
        self.assertEqual(self.agency.task_state(self.pc, "t4")["state"], "Executing")
        e = ExecutionEvidence("owner", "brain", self.j.epoch, "t4", "pc", 1,
                              "receipt4", "c" * 64)
        self.agency.stage_completion(self.pc, lease, e)
        reopened = Agency(self.j, lambda: self.now)
        self.assertEqual(reopened.task_state(self.pc, "t4")["state"], "Verifying")
        reopened.mark_uncertain("t4")
        self.assertFalse(reopened.task_state(self.pc, "t4")["shouldDispatchAction"])
        self.assertEqual(reopened.task_state(self.pc, "t4")["state"], "Unconfirmed")
        with self.assertRaises(StreamError):
            reopened.task_state(self.phone, "t4")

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
