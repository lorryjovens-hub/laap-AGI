import sqlite3
import unittest

from laap.scientific_runtime.learning_core import (
    RecursiveDiscoveryPolicy,
    ScientificLearningCore,
)


class _Ledger:
    def __init__(self):
        self.entries = []

    def append(self, **kwargs):
        class Entry:
            ledger_id = "ledger:test"
        self.entries.append(kwargs)
        return Entry()


class _HypothesisEngine:
    def generate(self, problem_id, observations, gaps, memory_ids):
        class H:
            def __init__(self, i, p):
                self.hypothesis_id = i
                self.priority = p
        return [H("h:1", 0.9), H("h:2", 0.8)]


class TestV66ScientificLearning(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        CREATE TABLE mug_scientific_memory (
          memory_id TEXT PRIMARY KEY, kind TEXT NOT NULL, content_json TEXT NOT NULL,
          confidence REAL NOT NULL, evidence_ids_json TEXT NOT NULL, tags_json TEXT NOT NULL,
          source_id TEXT, content_digest TEXT NOT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE mug_scientific_learning_events_v66 (
          learning_id TEXT PRIMARY KEY, evidence_id TEXT NOT NULL, decision_id TEXT NOT NULL,
          memory_id TEXT NOT NULL, ledger_id TEXT, cycle_id TEXT, hypothesis_id TEXT,
          learning_kind TEXT NOT NULL, trace_id TEXT,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """)
        self.ledger = _Ledger()
        self.core = ScientificLearningCore(
            self.db, self.ledger, _HypothesisEngine(),
            RecursiveDiscoveryPolicy(max_depth=2, max_children=2),
        )

    def test_accepted_benchmark_creates_capability_and_memory(self):
        result = self.core.record_accepted_evidence({
            "evidence_id": "e:1", "baseline_score": 0.5,
            "candidate_score": 0.75, "metric": "accuracy",
            "capability": "solver", "confidence": 0.95,
            "cycle_id": "c:1", "hypothesis_id": "h:1",
            "trace_id": "t:1", "kernel_digest": "k:1",
        }, "decision:1")
        self.assertTrue(result.accepted)
        self.assertEqual(result.capability_ledger_id, "ledger:test")
        self.assertEqual(self.core.status()["evidence"], 1)
        self.assertEqual(len(self.ledger.entries), 1)

    def test_generic_evidence_does_not_become_capability(self):
        result = self.core.record_accepted_evidence(
            {"evidence_id": "e:2", "trace_id": "t:2"}, "decision:2"
        )
        self.assertIsNone(result.capability_ledger_id)
        self.assertEqual(len(self.ledger.entries), 0)

    def test_recursive_policy_bounds_hypothesis_generation(self):
        self.assertEqual(len(self.core.propose_next_hypotheses(
            problem_id="p:1", observations=["obs"], gaps=["gap"], cycle_depth=0
        )), 2)
        self.assertEqual(self.core.propose_next_hypotheses(
            problem_id="p:1", observations=[], gaps=["gap"], cycle_depth=2
        ), [])


if __name__ == "__main__":
    unittest.main()
