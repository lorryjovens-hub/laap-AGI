"""Research-to-engineering evidence ledger, deliberately not an autonomous executor.

Trusted research reviewer admits evidence; trusted GitHub observer verifies
submission/CI against immutable SHA. No shell, model output, or remote commands.
"""
from __future__ import annotations

from contextlib import closing, contextmanager
from dataclasses import dataclass, asdict
from datetime import date
import hashlib
import json
import re
import sqlite3
import time
from urllib.parse import urlsplit


class PipelineError(ValueError):
    pass


def _text(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise PipelineError("invalid text")
    return value.strip()


def _https(url):
    value = _text(url, 2048)
    p = urlsplit(value)
    if p.scheme != "https" or not p.hostname or p.username or p.password:
        raise PipelineError("invalid source URL")
    return value


def _sha(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{40}", value):
        raise PipelineError("invalid commit SHA")
    return value


@dataclass(frozen=True)
class Source:
    source_id: str  # Stable DOI, arXiv ID, release/commit ID, or primary-source ID
    version: str
    url: str
    published: str
    evidence: str  # independently assessed "verified" or "research_claim"
    license: str  # SPDX ID or "no_code_reuse"; reviewer must verify it
    summary: str

    def validate(self):
        _text(self.source_id, 256)
        _text(self.version, 128)
        _https(self.url)
        if date.fromisoformat(self.published).isoformat() != self.published:
            raise PipelineError("invalid publication date")
        if self.evidence not in {"verified", "research_claim"}:
            raise PipelineError("invalid evidence grade")
        _text(self.license, 128)
        _text(self.summary, 4000)


@dataclass(frozen=True)
class Submission:
    repo: str
    pr_number: int
    head_branch: str
    head_sha: str
    base_branch: str
    draft: bool
    state: str
    merged: bool
    head_repo: str


@dataclass(frozen=True)
class Check:
    name: str
    head_sha: str
    status: str
    conclusion: str | None


class ResearchPipeline:
    """Durable, idempotent register and CAS state transitions.

    All adapters are configured by trusted host, not by research content.
    Observer must query the live authenticated GitHub API. A user/model-supplied
    JSON blob is not an observer. Required checks are a host policy, not a
    research item's choice. Verification does not merge a PR.
    """
    def __init__(self, path, *, repo_checks, reviewer, observe_pr, observe_checks,
                 clock=time.time):
        self.path = str(path)
        if not repo_checks or any(
            not re.fullmatch(r"lorryjovens-hub/[A-Za-z0-9_.-]+", r)
            or not names or any(not isinstance(n, str) or not n for n in names)
            for r, names in repo_checks.items()):
            raise PipelineError("explicit repo and required-check policy required")
        if not all(callable(x) for x in (reviewer, observe_pr, observe_checks)):
            raise PipelineError("trusted adapters required")
        self.repo_checks = {r: frozenset(names) for r, names in repo_checks.items()}
        self.reviewer = reviewer
        self.observe_pr = observe_pr
        self.observe_checks = observe_checks
        self.clock = clock
        with closing(self._connect()) as db, db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS research_items (
                id TEXT PRIMARY KEY, repo TEXT NOT NULL, capability TEXT NOT NULL,
                source TEXT NOT NULL, state TEXT NOT NULL,
                assessment TEXT, submission TEXT, verified_checks TEXT,
                updated INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS research_events (
                seq INTEGER PRIMARY KEY AUTOINCREMENT, item TEXT NOT NULL
                    REFERENCES research_items(id), state TEXT NOT NULL,
                payload TEXT NOT NULL, at INTEGER NOT NULL);
            """)

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=5000")
        db.execute("PRAGMA synchronous=FULL")
        return db

    @contextmanager
    def _tx(self):
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db

    @staticmethod
    def _json(value):
        return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)

    def _event(self, db, item, state, payload):
        db.execute("INSERT INTO research_events(item,state,payload,at) VALUES(?,?,?,?)",
                   (item, state, self._json(payload), int(self.clock())))

    def _row(self, db, item):
        row = db.execute("""SELECT repo,capability,source,state,assessment,submission,
                            verified_checks FROM research_items WHERE id=?""",
                         (item,)).fetchone()
        if row is None:
            raise PipelineError("item unavailable")
        return row

    def register(self, source, repo, capability):
        if not isinstance(source, Source) or repo not in self.repo_checks:
            raise PipelineError("repository or source unavailable")
        source.validate()
        capability = _text(capability, 128)
        # URL/summary changes cannot create duplicate work for the same evidence version.
        key = hashlib.sha256(self._json([source.source_id, source.version, repo,
                                        capability]).encode("utf-8")).hexdigest()
        data = self._json(asdict(source))
        with self._tx() as db:
            row = db.execute("SELECT source FROM research_items WHERE id=?", (key,)).fetchone()
            if row:
                if row[0] != data:
                    raise PipelineError("source conflict; review version explicitly")
                return key
            db.execute("INSERT INTO research_items VALUES(?,?,?,?,?,NULL,NULL,NULL,?)",
                       (key, repo, capability, data, "identified", int(self.clock())))
            self._event(db, key, "identified", {"source_id": source.source_id})
        return key

    def assess(self, item, *, impact, risks, acceptance):
        assessment = {"impact": _text(impact, 4000), "risks": _text(risks, 4000),
                      "acceptance": _text(acceptance, 4000)}
        current = self.get(item)
        if current["state"] != "identified":
            raise PipelineError("invalid transition")
        source = Source(**current["source"])
        if source.evidence != "verified" or self.reviewer(source, current["repo"], assessment) is not True:
            raise PipelineError("research not approved for implementation")
        with self._tx() as db:
            if self._row(db, item)[3] != "identified":
                raise PipelineError("state conflict")
            db.execute("UPDATE research_items SET state='assessed',assessment=?,updated=? WHERE id=?",
                       (self._json(assessment), int(self.clock()), item))
            self._event(db, item, "assessed", assessment)

    def begin(self, item):
        with self._tx() as db:
            if self._row(db, item)[3] != "assessed":
                raise PipelineError("invalid transition")
            db.execute("UPDATE research_items SET state='implementing',updated=? WHERE id=?",
                       (int(self.clock()), item))
            self._event(db, item, "implementing", {})

    def submit(self, item, pr_number):
        """Record an actual observed Draft PR; never synthesize or merge it."""
        if type(pr_number) is not int or pr_number < 1:
            raise PipelineError("invalid PR number")
        current = self.get(item)
        if current["state"] != "implementing":
            raise PipelineError("invalid transition")
        pr = self.observe_pr(current["repo"], pr_number)
        if (not isinstance(pr, Submission) or pr.repo != current["repo"]
                or pr.head_repo != pr.repo or pr.pr_number != pr_number
                or not pr.head_branch.startswith("research/")
                or pr.base_branch == pr.head_branch or pr.draft is not True
                or pr.state != "open" or pr.merged is not False):
            raise PipelineError("submission unverified")
        _sha(pr.head_sha)
        with self._tx() as db:
            if self._row(db, item)[3] != "implementing":
                raise PipelineError("state conflict")
            db.execute("UPDATE research_items SET state='submitted',submission=?,updated=? WHERE id=?",
                       (self._json(asdict(pr)), int(self.clock()), item))
            self._event(db, item, "submitted", asdict(pr))

    def verify(self, item):
        """Return False for pending/failed/ambiguous checks. Head drift is explicit."""
        current = self.get(item)
        if current["state"] != "submitted":
            raise PipelineError("invalid transition")
        expected = Submission(**current["submission"])
        if self.observe_pr(expected.repo, expected.pr_number) != expected:
            raise PipelineError("PR changed; do not certify stale head")
        checks = tuple(self.observe_checks(expected.repo, expected.head_sha))
        required = self.repo_checks[expected.repo]
        matched = {}
        for check in checks:
            if not isinstance(check, Check) or check.head_sha != expected.head_sha:
                raise PipelineError("check observation mismatch")
            if check.name in required:
                if check.name in matched:
                    return False
                matched[check.name] = check
        if set(matched) != required or any(
            c.status != "completed" or c.conclusion != "success" for c in matched.values()):
            return False
        if self.observe_pr(expected.repo, expected.pr_number) != expected:
            raise PipelineError("PR changed during verification")
        evidence = [asdict(matched[name]) for name in sorted(matched)]
        with self._tx() as db:
            row = self._row(db, item)
            if row[3] != "submitted" or row[5] != self._json(asdict(expected)):
                raise PipelineError("state conflict")
            db.execute("""UPDATE research_items SET state='verified',verified_checks=?,
                          updated=? WHERE id=?""",
                       (self._json(evidence), int(self.clock()), item))
            self._event(db, item, "verified", {"head_sha": expected.head_sha, "checks": evidence})
        return True

    def get(self, item):
        with closing(self._connect()) as db:
            row = self._row(db, item)
        return {"id": item, "repo": row[0], "capability": row[1],
                "source": json.loads(row[2]), "state": row[3],
                "assessment": json.loads(row[4]) if row[4] else None,
                "submission": json.loads(row[5]) if row[5] else None,
                "verified_checks": json.loads(row[6]) if row[6] else None}
