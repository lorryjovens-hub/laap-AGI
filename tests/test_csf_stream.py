import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from laap_brain.csf_stream import CsfJournal, VerifiedBody, StreamError


class CsfTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "csf.db"
        self.j = CsfJournal(self.path, "owner", "brain")
        self.pc = VerifiedBody("owner", "brain", "pc")
        self.phone = VerifiedBody("owner", "brain", "phone")

    def put(self, event="evt1", seq=0, revision=1):
        return self.j.publish(self.pc, event_id=event, expected_seq=seq, phase="thinking",
                              memory_revision=revision, state={"self_presence": 0.5},
                              memory_refs=["m1"], task_refs=["t1"])

    def test_reconnect_retry_and_restart(self):
        a = self.put()
        self.assertEqual(a, self.put())
        self.put("evt2", 1)
        r = CsfJournal(self.path, "owner", "brain")
        self.assertEqual(r.epoch, self.j.epoch)
        page = r.read(self.phone, epoch=r.epoch, limit=1)
        self.assertTrue(page["has_more"])
        self.assertEqual(page["frames"], [a])
        page = r.read(self.phone, epoch=r.epoch, after_seq=page["cursor"])
        self.assertEqual(page["cursor"], 2)
        self.assertFalse(page["frames"][0]["shouldDispatchAction"])

    def test_reject_other_owner_epoch_and_conflicts(self):
        self.put()
        for claim, epoch, cursor in [(VerifiedBody("other", "brain", "phone"), self.j.epoch, 0),
                                     (self.phone, "wrong", 0), (self.phone, self.j.epoch, 2)]:
            with self.assertRaises(StreamError):
                self.j.read(claim, epoch=epoch, after_seq=cursor)
        for args in [("evt1", 0, 2), ("evt2", 0, 1), ("evt2", 1, 0)]:
            with self.assertRaises(StreamError):
                self.put(*args)

    def test_concurrent_cas(self):
        def attempt(i):
            try:
                self.put("evt" + str(i))
                return True
            except StreamError:
                return False
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sum(pool.map(attempt, range(4))), 1)


if __name__ == "__main__":
    unittest.main()
