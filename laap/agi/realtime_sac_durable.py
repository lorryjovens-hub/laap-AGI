"""V7.2b durable SAC progress. One trusted owner of a SQLite Journal.

Plan and action reservation link is committed in the same transaction.
Recovery is inspect-only until an explicit host continuation; never replay
an attempted action automatically. No persisted authority or review tokens.
"""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass

from laap.agi.realtime_fabric import Journal, Action
from laap.agi.realtime_sac import Execution, Compiler, canonical, arguments, ident


class PlanError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Checkpoint:
    run_id: str
    digest: str
    state: str
    steps: tuple[tuple[str, str, str | None], ...]


class PlanJournal(Journal):
    """Extends the same SQLite connection as the action journal.

    Only one live host may open this database. No plan JSON or arguments are
    persisted; caller must retain original IR securely and recompile on resume.
    """
    def __init__(self, path: str):
        super().__init__(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        with self.db:
            self.db.execute("""CREATE TABLE IF NOT EXISTS sac_run (
                id TEXT PRIMARY KEY, digest TEXT NOT NULL, state TEXT NOT NULL,
                created REAL NOT NULL, updated REAL NOT NULL
            )""")
            if "incarnation" not in {r[1] for r in self.db.execute("PRAGMA table_info(sac_run)")}:
                self.db.execute("ALTER TABLE sac_run ADD COLUMN incarnation INTEGER NOT NULL DEFAULT 0")
            self.db.execute("""CREATE TABLE IF NOT EXISTS sac_step (
                run_id TEXT NOT NULL REFERENCES sac_run(id), position INTEGER NOT NULL,
                step_id TEXT NOT NULL, body TEXT NOT NULL, capability TEXT NOT NULL,
                state TEXT NOT NULL, action_id TEXT UNIQUE,
                PRIMARY KEY(run_id,position), UNIQUE(run_id,step_id)
            )""")
            self.db.execute("""CREATE TABLE IF NOT EXISTS sac_attestation (
                run_id TEXT NOT NULL, position INTEGER NOT NULL,
                evidence_ref TEXT NOT NULL, created REAL NOT NULL,
                PRIMARY KEY(run_id,position),
                FOREIGN KEY(run_id,position) REFERENCES sac_step(run_id,position)
            )""")
            # Base Journal has already converted pending action rows to unknown.
            # Recover from the authoritative action record, not an event sink.
            self.db.execute("""UPDATE sac_step SET state=COALESCE(
                (SELECT CASE WHEN a.status='verified' THEN 'verified'
                             WHEN a.status='reconciled' THEN 'reconcile'
                             ELSE 'unknown' END
                 FROM action_journal a WHERE a.id=sac_step.action_id), 'unknown')
                WHERE state='reserved'""")
            self.db.execute("""UPDATE sac_run SET state='suspended', updated=?
                WHERE state IN ('active','ready')""", (time.time(),))

    def create(self, run_id, plan):
        with self.db:
            now = time.time()
            self.db.execute("INSERT INTO sac_run(id,digest,state,created,updated) VALUES (?,?,?,?,?)",
                            (run_id,plan.digest,"ready",now,now))
            self.db.executemany("INSERT INTO sac_step VALUES (?,?,?,?,?,?,NULL)",
                [(run_id,i,s.id,s.body,s.capability,"waiting") for i,s in enumerate(plan.steps)])

    def checkpoint(self, run_id):
        row = self.db.execute("SELECT digest,state FROM sac_run WHERE id=?", (run_id,)).fetchone()
        if row is None:
            raise PlanError("unknown run")
        steps = self.db.execute("SELECT step_id,state,action_id FROM sac_step "
                                "WHERE run_id=? ORDER BY position",(run_id,)).fetchall()
        return Checkpoint(run_id,row[0],row[1],tuple(steps))

    def activate(self, run_id, plan, *, resume=False, verify_prefix=None):
        cp = self.checkpoint(run_id)
        if cp.digest != plan.digest or cp.state != ("suspended" if resume else "ready"):
            raise PlanError("run state or compiled digest mismatch")
        rows = self.db.execute("SELECT step_id,body,capability,state FROM sac_step "
                               "WHERE run_id=? ORDER BY position",(run_id,)).fetchall()
        if [(s.id,s.body,s.capability) for s in plan.steps] != [r[:3] for r in rows]:
            raise PlanError("plan binding mismatch")
        prefix = 0
        for row in rows:
            if row[3] in ("verified","attested") and prefix < len(rows):
                prefix += 1
            else:
                break
        if any(r[3] != "waiting" for r in rows[prefix:]):
            raise PlanError("unresolved or terminal attempted step")
        if resume and prefix:
            # Old receipts prove a historical effect, not current world state.
            if verify_prefix is None or verify_prefix(cp, plan.steps[:prefix]) is not True:
                raise PlanError("host must revalidate verified prefix before continuation")
        with self.db:
            result=self.db.execute("UPDATE sac_run SET state=?,updated=?,incarnation=incarnation+1 WHERE id=? AND state=?",
                ("completed" if prefix==len(rows) else "active",time.time(),run_id,cp.state))
            if result.rowcount!=1:
                raise PlanError("run changed")
        return prefix, self.db.execute("SELECT incarnation FROM sac_run WHERE id=?", (run_id,)).fetchone()[0]

    def is_active(self, run_id, incarnation):
        return self.db.execute("SELECT state,incarnation FROM sac_run WHERE id=?",
                               (run_id,)).fetchone()==("active",incarnation)

    def reserve_linked(self, action: Action, run_id: str, position: int, *, incarnation: int):
        """Atomic reservation: either both rows exist or neither does."""
        with self.db:
            run=self.db.execute("SELECT state,incarnation FROM sac_run WHERE id=?",(run_id,)).fetchone()
            step=self.db.execute("SELECT body,capability,state FROM sac_step WHERE run_id=? AND position=?",
                                 (run_id,position)).fetchone()
            prior=self.db.execute("SELECT 1 FROM sac_step WHERE run_id=? AND position<? "
                                  "AND state NOT IN ('verified','attested') LIMIT 1",
                                  (run_id,position)).fetchone()
            if run!=("active",incarnation) or step!=(action.body,action.capability,"waiting") or prior:
                raise PlanError("step unavailable")
            result=self.db.execute("INSERT OR IGNORE INTO action_journal VALUES (?,?,?,?,?,?)",
                (action.id,action.body,action.capability,"pending","",time.time()))
            if result.rowcount!=1:
                return False
            result=self.db.execute("UPDATE sac_step SET state='reserved',action_id=? "
                "WHERE run_id=? AND position=? AND state='waiting'",(action.id,run_id,position))
            if result.rowcount!=1:
                raise PlanError("step reservation conflict")
        return True

    def finish(self, action_id, status, detail):
        # Preserve the original action state machine, update linked step in
        # the SAME transaction before allowing the caller to advance.
        from laap.agi.realtime_fabric import Receipt
        if status not in ("verified","unknown"):
            raise PlanError("invalid action terminal status")
        with self.db:
            result=self.db.execute("UPDATE action_journal SET status=?,detail=? "
                "WHERE id=? AND status='pending'",(status,detail,action_id))
            if result.rowcount!=1:
                raise PlanError("invalid action transition")
            self.db.execute("UPDATE sac_step SET state=? WHERE action_id=? AND state='reserved'",
                            (status,action_id))
            if status=="unknown":
                self.db.execute("UPDATE sac_run SET state='suspended',updated=? WHERE id IN "
                    "(SELECT run_id FROM sac_step WHERE action_id=?)",(time.time(),action_id))
        return Receipt(action_id,status,detail)

    def reconcile(self, body, action_id, evidence_ref, resolution):
        # The base reconciliation commits independently. A crash between
        # transactions is recoverable: attest() reads the authoritative record.
        super().reconcile(body,action_id,evidence_ref,resolution)

    def attest(self, run_id, step_id, evidence_ref):
        """Host attests the intended postcondition, not merely action occurrence.

        Only 'effect_observed' reconciliation is eligible. A no-effect or
        compensated action requires a NEW plan; it is never silently retried.
        """
        if type(evidence_ref) is not str or not 0 < len(evidence_ref.strip()) <= 512:
            raise PlanError("evidence reference required")
        with self.db:
            row=self.db.execute("""SELECT s.position,s.state,a.status,r.resolution,p.state
                FROM sac_step s JOIN sac_run p ON p.id=s.run_id
                JOIN action_journal a ON a.id=s.action_id
                JOIN reconciliation r ON r.action_id=a.id
                WHERE s.run_id=? AND s.step_id=?""",(run_id,step_id)).fetchone()
            if (not row or row[1] not in ("unknown","reconcile")
                    or row[2:]!=("reconciled","effect_observed","suspended")):
                raise PlanError("step is not eligible for attestation")
            self.db.execute("INSERT INTO sac_attestation VALUES (?,?,?,?)",
                            (run_id,row[0],evidence_ref,time.time()))
            self.db.execute("UPDATE sac_step SET state='attested' WHERE run_id=? AND position=?",
                            (run_id,row[0]))

    def stop(self, run_id, *, incarnation, completed=False):
        with self.db:
            if completed:
                remaining=self.db.execute("SELECT 1 FROM sac_step WHERE run_id=? "
                    "AND state NOT IN ('verified','attested') LIMIT 1",(run_id,)).fetchone()
                if remaining:
                    raise PlanError("cannot complete unfinished plan")
            self.db.execute("UPDATE sac_run SET state=?,updated=? WHERE id=? AND state='active' AND incarnation=?",
                ("completed" if completed else "suspended",time.time(),run_id,incarnation))


class DurableExecution(Execution):
    """SAC lifecycle on a PlanJournal; resume always requires new reviews."""
    def __init__(self, compiler, runtime, raw_ir, *, resume_id=None, verify_prefix=None, **kwargs):
        if not isinstance(runtime.journal,PlanJournal):
            raise PlanError("durable execution requires PlanJournal")
        super().__init__(compiler,runtime,raw_ir,**kwargs)
        self.store=runtime.journal
        if resume_id is None:
            self.store.create(self.run_id,self.plan)
        else:
            self.run_id=ident(resume_id)
        self._index,self.incarnation=self.store.activate(self.run_id,self.plan,
            resume=resume_id is not None,verify_prefix=verify_prefix)
        if self._index==len(self.plan.steps):
            self.status="completed"

    def _live(self):
        return super()._live() and self.store.is_active(self.run_id,self.incarnation)

    async def _dispatch_action(self, action):
        return await self.runtime.dispatch(action,
            reserve=lambda a:self.store.reserve_linked(a,self.run_id,self._index,incarnation=self.incarnation))

    def _record(self, step, action_id, status, detail):
        if self.status in ("completed","halted"):
            self.store.stop(self.run_id,incarnation=self.incarnation,completed=self.status=="completed")
        return super()._record(step,action_id,status,detail)

    def prepare(self):
        try:
            return super().prepare()
        except Exception:
            if self.status=="halted":
                self.store.stop(self.run_id,incarnation=self.incarnation)
            raise

    def interrupt(self):
        if not self.store.is_active(self.run_id,self.incarnation):
            self.status="halted"
            self._review=None
            return
        try:
            super().interrupt()
        finally:
            self.store.stop(self.run_id,incarnation=self.incarnation)
