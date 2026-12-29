import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from laap_brain.research_pipeline import Source, Submission, Check, ResearchPipeline, PipelineError


class ResearchTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "research.db"
        self.repo = "lorryjovens-hub/laap-AGI"
        self.sha = "a" * 40
        self.source = Source("arxiv:fixture", "v1", "https://example.org/research",
                             "2026-12-23", "verified", "no_code_reuse", "Fixture")
        self.pr = Submission(self.repo, 10, "research/fixture", self.sha,
                             "main", True, "open", False, self.repo)
        self.checks = [Check("contract", self.sha, "queued", None)]
        self.pipeline = self.open()

    def open(self):
        return ResearchPipeline(self.path, repo_checks={self.repo: {"contract"}},
            reviewer=lambda source, repo, assessment: True,
            observe_pr=lambda repo, number: self.pr,
            observe_checks=lambda repo, sha: self.checks)

    def register(self):
        return self.pipeline.register(self.source, self.repo, "memory")

    def start(self):
        key = self.register()
        self.pipeline.assess(key, impact="isolation", risks="cross tenant",
                             acceptance="negative cross-tenant test")
        self.pipeline.begin(key)
        return key

    def test_dedupe_and_persistence(self):
        key = self.register()
        self.assertEqual(self.register(), key)
        self.assertEqual(self.open().get(key)["state"], "identified")
        with self.assertRaises(PipelineError):
            self.pipeline.register(replace(self.source, summary="different"),
                                   self.repo, "memory")
        with self.assertRaises(PipelineError):
            self.pipeline.register(self.source, "external/foreign", "memory")

    def test_claim_cannot_trigger_implementation(self):
        source = replace(self.source, evidence="research_claim")
        key = self.pipeline.register(source, self.repo, "memory")
        with self.assertRaises(PipelineError):
            self.pipeline.assess(key, impact="impact", risks="risk", acceptance="test")
        with self.assertRaises(PipelineError):
            self.pipeline.begin(key)

    def test_actual_pr_and_exact_ci(self):
        key = self.start()
        with self.assertRaises(PipelineError):
            self.pipeline.submit(key, 11)
        self.pipeline.submit(key, 10)
        self.assertFalse(self.pipeline.verify(key))
        self.checks = [Check("contract", self.sha, "completed", "failure")]
        self.assertFalse(self.pipeline.verify(key))
        self.checks = [Check("contract", self.sha, "completed", "success")]
        self.pr = replace(self.pr, head_sha="b" * 40)
        with self.assertRaises(PipelineError):
            self.pipeline.verify(key)
        self.pr = replace(self.pr, head_sha=self.sha)
        self.checks.append(self.checks[0])
        self.assertFalse(self.pipeline.verify(key))
        self.checks.pop()
        self.assertTrue(self.pipeline.verify(key))
        result = self.open().get(key)
        self.assertEqual(result["state"], "verified")
        self.assertEqual(result["verified_checks"][0]["head_sha"], self.sha)

    def test_forbid_non_draft_or_other_repo(self):
        key = self.start()
        self.pr = replace(self.pr, draft=False)
        with self.assertRaises(PipelineError):
            self.pipeline.submit(key, 10)
        self.pr = replace(self.pr, draft=True, head_repo="external/foreign")
        with self.assertRaises(PipelineError):
            self.pipeline.submit(key, 10)
