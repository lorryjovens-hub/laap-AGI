import tempfile
import unittest
from pathlib import Path

from laap.native_harness import Action, Finish, Harness, Journal, Conflict, UncertainAction


class Model:
    def decide(self, state):
        if state.observations:
            return Finish({"answer": state.observations[-1]["result"]["value"]})
        return Action("echo", {"value": 42})


class Executor:
    def __init__(self, fail=False):
        self.calls = 0
        self.fail = fail

    def execute(self, capability, arguments, action_id):
        self.calls += 1
        if self.fail:
            raise OSError("transport lost")
        return arguments


class Verifier:
    def verify(self, state):
        return state.candidate == {"answer": 42}, {"check": "expected value"}


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "events.db"
        self.journal = Journal(self.path)
        self.session = self.journal.create("echo the answer").session_id
        self.executor = Executor()

    def harness(self, executor=None, authorize=lambda state, action: True):
        return Harness(Journal(self.path), Model(), executor or self.executor,
                       Verifier(), authorize)

    def test_restart_and_verify(self):
        self.assertEqual(self.harness().step(self.session).status, "ready")
        self.assertEqual(self.harness().step(self.session).status, "verifying")
        result = self.harness().step(self.session)
        self.assertEqual(result.status, "succeeded")
        self.assertEqual(result.evidence, {"check": "expected value"})
        self.assertEqual(self.harness().step(self.session).sequence, result.sequence)
        self.assertEqual(self.executor.calls, 1)

    def test_denied_no_effect(self):
        with self.assertRaises(PermissionError):
            self.harness(authorize=lambda s, a: False).step(self.session)
        self.assertEqual(self.executor.calls, 0)
        self.assertEqual(self.journal.load(self.session).sequence, 1)

    def test_uncertain_never_retries(self):
        executor = Executor(fail=True)
        with self.assertRaises(OSError):
            self.harness(executor).step(self.session)
        state = self.journal.load(self.session)
        self.assertEqual(state.status, "pending")
        with self.assertRaises(UncertainAction):
            self.harness(executor).step(self.session)
        self.assertEqual(executor.calls, 1)
        with self.assertRaises(ValueError):
            self.harness().reconcile(self.session, "wrong", {"value": 42})
        self.harness().reconcile(self.session, state.pending["action_id"], {"value": 42})
        self.assertEqual(self.harness().step(self.session).status, "verifying")
        self.assertEqual(self.harness().step(self.session).status, "succeeded")

    def test_stale_sequence(self):
        self.journal.append(self.session, 1, "candidate", {"answer": 0})
        with self.assertRaises(Conflict):
            self.journal.append(self.session, 1, "candidate", {"answer": 42})
        self.assertEqual(self.harness().step(self.session).status, "rejected")

    def test_invalid_transition(self):
        with self.assertRaises(ValueError):
            self.journal.append(self.session, 1, "accepted", {"check": "fake"})
        self.assertEqual(self.journal.load(self.session).status, "ready")


if __name__ == "__main__":
    unittest.main()
