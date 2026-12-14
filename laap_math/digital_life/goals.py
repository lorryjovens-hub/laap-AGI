from __future__ import annotations
from .cognition import Goal

class GoalHierarchy:
    def __init__(self): self.goals={}
    def add(self,goal:Goal):
        if goal.parent_id and goal.parent_id not in self.goals: raise ValueError("parent goal not found")
        self.goals[goal.goal_id]=goal; return goal
    def active(self):
        return sorted((g for g in self.goals.values() if g.status=="active"),key=lambda x:(-x.level,-x.priority))
    def top(self): return self.active()[0] if self.active() else None
    def snapshot(self): return [g.__dict__ for g in self.goals.values()]
