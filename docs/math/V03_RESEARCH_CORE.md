# V0.3 Research Core

V0.3 turns the platform into a bounded AI research runtime.

## Components
- OpenAI, Anthropic and OpenAI-compatible provider adapters
- bounded research loop
- explicit tool registry and permission boundary
- Lean verification worker boundary
- model metadata and usage capture

## Correctness invariants
- model output is a proposal, not evidence
- the loop has a hard step budget
- tool execution is explicit and permissioned
- Lean is not reported as kernel-verified until an isolated trusted worker actually checks it
- provider credentials remain environment-managed

## Next
V0.4: real sandbox executor, durable loop checkpoints, structured actions, ingestion workers and live graph APIs.
