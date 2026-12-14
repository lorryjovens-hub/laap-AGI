from __future__ import annotations

import json
from dataclasses import asdict

from .models import DriveState, LifePhase, LifeState, SensorySignal, SignalType
from .cognition import Goal, SelfModel
from .goals import GoalHierarchy
from .world_model import ResearchWorldModel


class LifePersistence:
    """Hydrates a DigitalResearchLife from the durable MUG control plane."""

    def __init__(self, db):
        self.db = db

    def hydrate(self, life):
        row = self.db.execute(
            "SELECT state_json FROM mug_digital_lives WHERE life_id=?",
            (life.life_id,),
        ).fetchone()
        if row:
            raw = json.loads(row["state_json"])
            drives = raw.get("drives", {})
            life.state = LifeState(
                phase=LifePhase(raw.get("phase", LifePhase.WAKE.value)),
                energy=float(raw.get("energy", 1.0)),
                arousal=float(raw.get("arousal", .2)),
                integrity=float(raw.get("integrity", 1.0)),
                drives=DriveState(
                    float(drives.get("curiosity", .5)),
                    float(drives.get("coherence", .8)),
                    float(drives.get("safety", 1.0)),
                    float(drives.get("progress", .5)),
                    float(drives.get("novelty", .5)),
                ).clamp(),
                active_goal=raw.get("active_goal"),
                last_action=raw.get("last_action"),
                cycle=int(raw.get("cycle", 0)),
            )

        model = self.db.execute(
            "SELECT model_json FROM mug_life_self_models WHERE life_id=?",
            (life.life_id,),
        ).fetchone()
        if model:
            raw = json.loads(model["model_json"])
            life.self_model = SelfModel(
                identity=raw.get("identity", life.life_id),
                capabilities=set(raw.get("capabilities", [])),
                limitations=set(raw.get("limitations", [])),
                permissions=set(raw.get("permissions", [])),
                beliefs=raw.get("beliefs", {}),
                current_intent=raw.get("current_intent"),
                uncertainty=float(raw.get("uncertainty", .5)),
            )

        life.goals = GoalHierarchy()
        goals = self.db.execute(
            "SELECT goal_id,title,level,parent_id,priority,status FROM mug_life_goals "
            "WHERE life_id=? ORDER BY level, created_at",
            (life.life_id,),
        ).fetchall()
        pending = [dict(g) for g in goals]
        while pending:
            progressed = False
            for raw in pending[:]:
                if raw["parent_id"] is None or raw["parent_id"] in life.goals.goals:
                    life.goals.add(Goal(
                        raw["goal_id"], raw["title"], int(raw["level"]),
                        raw["parent_id"], float(raw["priority"]), raw["status"],
                    ))
                    pending.remove(raw)
                    progressed = True
            if not progressed:
                # Preserve the durable record without silently inventing a parent.
                break

        life.events = []
        event_rows = self.db.execute(
            "SELECT event_id,phase,event_type,payload_json,occurred_at "
            "FROM mug_life_events WHERE life_id=? ORDER BY created_at, rowid LIMIT 2000",
            (life.life_id,),
        ).fetchall()
        for row in event_rows:
            from .models import LifeEvent
            life.events.append(LifeEvent(
                row["event_id"], LifePhase(row["phase"]), row["event_type"],
                json.loads(row["payload_json"]), row["occurred_at"],
            ))

        signal_rows = self.db.execute(
            "SELECT signal_id,source,signal_type,content_json,salience,confidence,created_at "
            "FROM mug_life_signals WHERE life_id=? ORDER BY created_at, rowid LIMIT 1000",
            (life.life_id,),
        ).fetchall()
        life.world = ResearchWorldModel()
        for signal in life.perception.buffer:
            life.world.observe(signal)

        life.perception.buffer = [
            SensorySignal(
                r["signal_id"], r["source"], SignalType(r["signal_type"]),
                json.loads(r["content_json"]), float(r["salience"]),
                float(r["confidence"]), r["created_at"],
            ) for r in signal_rows
        ]
        return life
