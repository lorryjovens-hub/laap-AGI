# V2.5.1 Model Runtime and Proof Loop

The runtime resolves a model by mathematical capability, executes an injected provider adapter, and records bounded usage.

The proof loop is deliberately simple and auditable:

generate candidate -> external verifier -> diagnostics -> repair request -> verify again.

The verifier is not implemented by the model harness. A production Lean verifier must be backed by the existing LAAP Lean sandbox. A successful model response never becomes trusted merely because it is syntactically plausible.

## Production boundary

Provider credentials, endpoints, HTTP clients and local inference engines remain deployment configuration. The harness owns routing, budgets, adapters, proof-loop state and evaluation contracts.

## Next integration

Wire the existing LeanSandbox into the Verifier protocol, expose invocation telemetry through the V2.5 SQL schema, and connect model selection to V2.3 benchmark scores.
