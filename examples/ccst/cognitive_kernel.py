"""LAAP CCST v0.1: deterministic functional-affect experiment, not consciousness."""
from dataclasses import dataclass, asdict, replace
import math
import json


def bounded(x, low=0.0, high=1.0):
    if not math.isfinite(x):
        raise ValueError('non-finite state')
    return min(high, max(low, x))


@dataclass(frozen=True)
class Affect:
    valence: float = 0.0
    arousal: float = 0.0
    uncertainty: float = 0.0

    def __post_init__(self):
        for x, lo in ((self.valence, -1), (self.arousal, 0), (self.uncertainty, 0)):
            if not math.isfinite(x) or not lo <= x <= 1:
                raise ValueError('affect outside domain')


@dataclass(frozen=True)
class Event:
    event_id: str
    reward: float
    expected_reward: float
    uncertainty: float

    def __post_init__(self):
        if not self.event_id or not all(math.isfinite(x) for x in (self.reward, self.expected_reward, self.uncertainty)):
            raise ValueError('invalid event')
        if not (-1 <= self.reward <= 1 and -1 <= self.expected_reward <= 1 and 0 <= self.uncertainty <= 1):
            raise ValueError('event outside domain')


@dataclass(frozen=True)
class State:
    subject_id: str
    tick: int = 0
    affect: Affect = Affect()
    memory: tuple = ()  # event id and salience, demonstration only


def transition(state: State, event: Event, affect_enabled=True):
    if any(eid == event.event_id for eid, _ in state.memory):
        return state
    delta = event.reward - event.expected_reward
    old = state.affect
    a = Affect(bounded(.8 * old.valence + .35 * delta, -1),
               bounded(.75 * old.arousal + .25 * abs(delta)),
               bounded(.8 * old.uncertainty + .2 * event.uncertainty)) if affect_enabled else Affect()
    salience = bounded(.35 * abs(delta) + .45 * a.arousal + .2 * a.uncertainty)
    return State(state.subject_id, state.tick + 1, a, state.memory + ((event.event_id, salience),))


def policy(state: State, allowed_actions, affect_enabled=True):
    # The caller supplies trusted authorized actions; affect never grants permissions.
    a = state.affect if affect_enabled else Affect()
    scores = {'explore': .6 + .35 * a.valence - .5 * a.uncertainty - .25 * a.arousal,
              'verify': .4 + .5 * a.uncertainty + .35 * a.arousal - .2 * a.valence,
              'defer': .1}
    candidates = {k: v for k, v in scores.items() if k in allowed_actions}
    return max(candidates, key=candidates.get) if candidates else None


def checkpoint(state: State):
    return json.dumps(asdict(state), sort_keys=True, allow_nan=False)


def restore(payload):
    d = json.loads(payload)
    return State(d['subject_id'], d['tick'], Affect(**d['affect']), tuple(tuple(x) for x in d['memory']))


def demo():
    initial = State('laap-demo')
    events = [Event(str(i), -1, .5, .9) for i in range(3)]
    active = control = initial
    for e in events:
        active = transition(active, e)
        control = transition(control, e, False)
    actions = {'explore', 'verify', 'defer'}
    neutral = replace(active, affect=Affect())  # intervention: other state held fixed
    return {'active_affect': asdict(active.affect), 'active_action': policy(active, actions),
            'ablation_action': policy(control, actions, False),
            'intervention_action': policy(neutral, actions),
            'active_memory': active.memory, 'ablation_memory': control.memory}


if __name__ == '__main__':
    print(json.dumps(demo(), indent=2))
