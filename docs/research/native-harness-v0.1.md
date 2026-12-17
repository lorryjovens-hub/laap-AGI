# LAAP Native Agent Harness V0.1

## Scope

Companion to the existing ConsciousnessHarness in laap/agi/consciousness_integrator.py,
not a replacement for its global workspace, affective engine or metacognition.
The execution runtime separates model decisions, durable session state, execution
and independent verification. This is an opt-in library; no existing runtime is
automatically rewired.

## State machine

new -> ready -> pending -> ready (repeat) -> verifying -> succeeded/rejected.
The journal commits an intent before external execution. An ambiguous outcome
remains pending across restarts. A trusted operator must confirm the original
executor has stopped and independently reconcile the outcome; no automatic
re-execution. This is not exactly-once distributed execution.

SQLite WAL + synchronous FULL + optimistic expected sequence provide local
transaction durability and competing-controller conflict detection. The replayed
event log is the source of truth. It is not a cryptographic audit log.

## Integration contract

- Model.decide(State) -> Action | Finish
- Executor.execute(capability, arguments, action_id) -> JSON object
- authorize(State, Action) -> bool (trusted host policy; explicit True required)
- Verifier.verify(State) -> (bool, nonempty evidence object)
- Journal stores one session per identifier; the host must enforce ownership.

Run one bounded transition with Harness.step(session_id). Model, policy and
verifier should be side-effect free; execute is the only action boundary.
The host owns timeout, resource budgets, scheduling, sandbox, identity, and
credential filtering. Do not pass secrets to the journal. Do not expose Journal
or reconcile to untrusted callers. Use a local protected file system.

## Verification

From repository root:
    python -m unittest discover -s tests -p test_native_harness.py -v

Cases: restart, independent verification, deny-before-effect, uncertain outcome,
manual reconciliation, stale sequence, invalid transitions. No paid model calls.

## Roadmap

V0.2 context budgets and memory references; V0.3 typed capability compilation,
MCP adapters and sandbox; V0.4 swarm scheduling; V0.5 LAIP/LifeKey and device
bindings; V0.6 evidence and learning. Before production add schema migration,
bounded log retention, tenant ACLs, leases/fencing for external actions,
policy audit, encrypted persistence, integration and fault-injection testing.

## Primary research

- https://www.anthropic.com/research/building-effective-agents
- https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- https://www.anthropic.com/engineering/code-execution-with-mcp
- https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents

See the broader LAAP-R&D-HARNESS-001 research proposal for all 20 articles.
