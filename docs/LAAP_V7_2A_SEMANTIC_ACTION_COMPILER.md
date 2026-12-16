# LAAP V7.2a — Semantic Action Compiler

## Scope
A typed, bounded Intent IR v1 and deterministic dependency compiler, not a
natural-language planner. Model or application supplies JSON; the trusted host
registers logical target/operation bindings. Backends are metadata labels;
this slice implements the generic contract and tests the V7.1c scratchpad
adapter, not an arbitrary MCP server, API client, or hardware driver.

```mermaid
flowchart TD
  A[Untrusted structured intent] --> B[Strict JSON / bounded IR]
  B --> C[Capability schema and sealed host registry]
  C --> D[Deterministic topological order + digest]
  D --> E[Fresh resource version + exact compiled effect]
  E --> F[Single-use trusted host review]
  F --> G[V7.0b frame, short grant, durable journal]
  G --> H[Adapter execution and postcondition]
  H --> I[Verified step feedback]
  I --> E
  H --> J[Unknown / deny / interrupt: halt]
```

## IR contract
```json
{"version":1,"steps":[
  {"id":"write","target":"pad","operation":"text","arguments":{"value":"hello"},"depends_on":[]},
  {"id":"mark","target":"pad","operation":"mark","arguments":{"value":true},"depends_on":["write"]}
]}
```

- Exact keys, maximum 32 steps and 32 KiB encoded IR; duplicate JSON keys,
  nonfinite values, unknown targets, invalid arguments, missing dependencies,
  self edges and cycles are rejected. Independent ready steps are sorted by ID.
- Registry is sealed after host configuration. Binding maps logical target
  and operation to an explicit runtime body/capability, backend label, strict
  semantic validator, trusted version reader and parameter binder.
- Plan digest includes resolved body, capability, backend, arguments and DAG.
  It identifies content, not a signature or authorization. Compiler does
  not call version readers, grant authority, or execute effects.
- All steps require a fresh local trusted review of exact bound parameters,
  resource version and generation. The single-use token is consumed before
  any await. Human approval is not inferred from model output.
- Each review reobserves resource version and checks all participating body
  epochs; no stale review is refreshed. V7.0b remains the authority and
  durable action-journal owner. A verified receipt advances the plan.
  Any denial, unknown result, interruption or exception halts execution.
- Serial execution is deliberate: no parallel effects, rollback, hidden
  retries, automatic dependency replan or crash-resume. Plan progress is
  process-local; inspect the durable per-action journal before replanning.
  A host must ensure exclusive ownership of the involved bodies and grants.
- Feedback contains step/action IDs and outcome, not raw arguments. An
  optional trusted sink may forward it into a cognitive bus. Sink failures
  cannot authorize another action. No remote API or model tool is registered.
- Host binders and validators must be pure, deterministic and bounded.
  Resource version probes and external effect adapters require independent
  CAS/fencing at their actual effect boundary; a digest is not CAS.

## Verification
Tests cover deterministic compilation, sealed registry, malformed IR and
cycles, two-body execution, real runtime journal receipts, exact approvals,
ABA revision, cross-body epoch changes, expiry, rejection, existing grants,
unknown postconditions and in-flight takeover. Existing CI reference,
Tk/Xvfb and local WebSocket jobs are retained.

## Next
V7.2b: host-owned persistent plan lifecycle and reconciliation linking action
IDs to plan digest; typed provider planner output; explicit read-only capability
discovery over MCP; separately consented API/MCP adapters with independent
scope, schema, version and postcondition checks. No deployment of general
purpose device actions until these and full-package regression are validated.


The runtime now uses a Python 3.11+ timeout scope and checks parent task
cancellation even when an adapter suppresses cancellation or translates it
into an ordinary exception. This does not undo already executed effects;
uncertain effects remain unknown and require reconciliation. Tests exercise
this path and confirm the approved compiled parameters are never rebound.
CI uses ubuntu-24.04 rather than the rolling ubuntu-latest image to reduce
unrelated distribution/package-source drift.
