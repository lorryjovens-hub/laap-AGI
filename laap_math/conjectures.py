from __future__ import annotations
from dataclasses import dataclass
from enum import Enum

class ConjectureState(str,Enum):
    PROPOSED="proposed"; OPEN="open"; SUPPORTED="supported"; REFUTED="refuted"; FORMALIZED="formalized"; PROVED="proved"; DISPROVED="disproved"; SUPERSEDED="superseded"

_ALLOWED={
ConjectureState.PROPOSED:{ConjectureState.OPEN,ConjectureState.SUPERSEDED},
ConjectureState.OPEN:{ConjectureState.SUPPORTED,ConjectureState.REFUTED,ConjectureState.FORMALIZED,ConjectureState.SUPERSEDED},
ConjectureState.SUPPORTED:{ConjectureState.FORMALIZED,ConjectureState.REFUTED,ConjectureState.PROVED,ConjectureState.SUPERSEDED},
ConjectureState.REFUTED:{ConjectureState.SUPERSEDED},
ConjectureState.FORMALIZED:{ConjectureState.PROVED,ConjectureState.DISPROVED,ConjectureState.SUPERSEDED},
ConjectureState.PROVED:{ConjectureState.SUPERSEDED},
ConjectureState.DISPROVED:{ConjectureState.SUPERSEDED},
ConjectureState.SUPERSEDED:set(),
}

@dataclass(frozen=True)
class ConjectureTransition:
    conjecture_id:str; old_state:ConjectureState; new_state:ConjectureState; evidence_id:str|None; actor:str

class ConjectureLifecycle:
    def __init__(self): self.state={}
    def transition(self,conjecture_id,new_state,actor,evidence_id=None):
        old=self.state.get(conjecture_id,ConjectureState.PROPOSED)
        if new_state not in _ALLOWED[old]: raise ValueError(f"invalid conjecture transition: {old.value}->{new_state.value}")
        self.state[conjecture_id]=new_state
        return ConjectureTransition(conjecture_id,old,new_state,evidence_id,actor)
