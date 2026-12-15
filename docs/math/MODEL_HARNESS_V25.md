# LAAP Mathematical Model Harness V2.5

V2.5 introduces a provider-neutral mathematical model layer.

## Contracts

- MathModelSpec describes capabilities, formal systems, context limits, tool use and locality.
- MathModelRegistry is the canonical runtime registry.
- MathModelRouter selects compatible models by task and formal system.
- Adapters isolate provider APIs from the research runtime.
- MathModelEnsemble provides contextual consensus only.
- Verifier is an explicit boundary; model output is never VERIFIED merely because an ensemble agrees.

## Initial providers

The first adapter targets DeepSeek-Prover as a Lean proof/formalization specialist. An OpenAI-compatible adapter supports provider-neutral deployment without coupling the core to one vendor.

The transport/auth layer is injected. Production secrets, endpoints, rate limits and model-specific request schemas belong outside the mathematical core.

## Integration target

V2.4 Research Swarm agents will resolve model capabilities through this harness. V2.3 benchmark cases will become the evaluation interface. The next step is to connect real provider clients, Lean verification, invocation telemetry and benchmark-driven routing policy.

## Trust

KERNEL_VERIFIED remains exclusively attributable to the Lean verification boundary.
