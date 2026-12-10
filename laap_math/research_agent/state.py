"""Explicit research-run state machine; terminal states cannot be mutated."""
from __future__ import annotations
from enum import StrEnum

class RunStatus(StrEnum):
    CREATED="CREATED"; RUNNING="RUNNING"; PAUSED="PAUSED"; SUCCEEDED="SUCCEEDED"; FAILED="FAILED"; CANCELLED="CANCELLED"

_ALLOWED={
    RunStatus.CREATED:{RunStatus.RUNNING,RunStatus.CANCELLED},
    RunStatus.RUNNING:{RunStatus.PAUSED,RunStatus.SUCCEEDED,RunStatus.FAILED,RunStatus.CANCELLED},
    RunStatus.PAUSED:{RunStatus.RUNNING,RunStatus.CANCELLED},
    RunStatus.SUCCEEDED:set(), RunStatus.FAILED:set(), RunStatus.CANCELLED:set(),
}

def transition(current: RunStatus, target: RunStatus) -> RunStatus:
    if target not in _ALLOWED[current]: raise ValueError(f"invalid research-run transition: {current} -> {target}")
    return target
