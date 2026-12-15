# MUG V2.4 — Multi-Agent Mathematical Research Swarm

V2.4 turns the V1.9 agent DAG into a bounded asynchronous research swarm.

## Architecture

Discovery Frontier -> Swarm Coordinator -> specialized agents -> shared evidence bus -> critic/synthesizer -> formal verification boundary -> MUG

Default roles:
1. Explorer
2. Literature
3. Counterexample
4. Proof
5. Formalizer
6. Critic
7. Synthesizer

## Runtime guarantees
- deterministic task IDs
- dependency-gated execution
- bounded parallelism
- agent/tool budgets
- anti-duplication leases
- shared evidence bus
- failure memory
- explicit task states
- contextual consensus

## Trust model

Agent findings are proposals. Consensus is not proof. Evidence is not automatically trusted. The swarm must not mutate canonical MUG state directly. Only the existing formal verification boundary can establish a kernel-verified theorem.

## Persistence

storage/research_swarm_v24.sql stores runs, tasks, findings, leases, and evidence. Production workers should use transactional leases and row locking.

## Next layer

V2.5 should learn routing policy from V2.3 benchmark outcomes and V2.4 failure memory, with reproducible policy versions and resource-aware evaluation.
