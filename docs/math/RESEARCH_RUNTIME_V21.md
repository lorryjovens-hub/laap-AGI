# V2.1 — Autonomous Mathematical Research Runtime

V2.1 connects the mathematical research control plane to real model and tool execution.

ResearchTask -> role policy -> ModelRouter -> structured proposal -> permissioned ToolRegistry -> AgentFinding.

Security invariants:
- model output is untrusted data;
- tool names are allow-listed by role permissions;
- tool execution receives a scoped ToolContext;
- kernel verification remains an explicit trusted boundary;
- runtime never mutates MUG directly;
- findings remain proposals until provenance/evidence and formal verification establish stronger trust.

Durable execution:
ResearchAgentJobRunner bridges ResearchQueue leases/retries with asynchronous model/tool execution. Queue idempotency keys are task-derived.

Next: connect findings to ResearchTrace/EvidenceBundle and replace in-memory V2.0 cycle execution with durable agent jobs.
