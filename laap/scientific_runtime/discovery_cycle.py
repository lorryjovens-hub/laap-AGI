from __future__ import annotations
from dataclasses import dataclass
from laap_math.science_brain import HypothesisEngine, ResearchMemory, ResearchSwarmCoordinator

@dataclass(frozen=True)
class DiscoveryCycleResult:
    cycle_id: str
    question_id: str
    hypothesis_ids: tuple[str, ...]
    job_ids: tuple[str, ...]
    status: str

class EndToEndDiscoveryCycle:
    """Coordinate MUG hypothesis generation and durable Research Jobs."""
    def __init__(self, store, memory=None, hypotheses=None, swarm=None):
        self.store = store
        self.memory = memory or store.science_memory
        self.hypotheses = hypotheses or store.hypothesis_engine
        self.swarm = swarm or store.swarm

    def start(self, cycle_id, question_id, statement, observations, gaps, domains=None):
        domain_text = ", ".join(domains or ()) or "general science"
        item = self.memory.remember({
            "memory_id": f"observation:{cycle_id}",
            "kind": "problem",
            "content": f"{statement} | domains={domain_text}",
            "confidence": 0.8,
            "evidence_ids": (),
            "tags": tuple(domains or ()),
            "metadata": {"cycle_id": cycle_id, "question_id": question_id},
        })
        hypotheses = self.hypotheses.generate(question_id, observations, gaps, (item.memory_id,))
        job_ids = []
        for hypothesis in hypotheses:
            self.store.save_hypothesis(question_id, hypothesis)
            for task in self.swarm.plan(hypothesis.__dict__):
                action = {
                    "proof_agent": "prove",
                    "counterexample_agent": "research",
                    "experiment_agent": "explore",
                    "review_agent": "verify",
                    "conjecture_agent": "research",
                }.get(task.role.value, "research")
                job = self.store.jobs.enqueue(
                    f"hypothesis:{hypothesis.hypothesis_id}",
                    {"action": action, "hypothesis_id": hypothesis.hypothesis_id,
                     "task_id": task.task_id, "cycle_id": cycle_id,
                     "question_id": question_id, "objective": task.objective},
                    f"cycle:{cycle_id}:task:{task.task_id}",
                )
                job_ids.append(job.job_id)
        return DiscoveryCycleResult(cycle_id, question_id,
            tuple(h.hypothesis_id for h in hypotheses), tuple(job_ids), "planned")
