# LAAP Repository Architecture Audit — 2026-12-14

## Scope and evidence

This audit was performed against the public repository tree and the current
stacked development branch, not inferred from the two strategy documents alone.

- Repository: lorryjovens-hub/laap-AGI
- Default branch: main
- V6.7 PR #85: open, draft, not merged
- V6.8 PR #86: open, draft, not merged
- V6.9 branch: feat/laap-v6.9-nexus-runtime-integration, based on the V6.8 head
- V6.8 branch tree inspected: 775 entries, including 68 test files and 68 docs
- The main branch tree inspected during this audit had 292 entries. The active
  V6.7/V6.8 work is therefore ahead on stacked feature branches and is not yet
  part of main.

The branch chain is intentional: V6.7 → V6.8 → V6.9. Do not retarget V6.9 to
main until the preceding PRs have been reviewed and integrated.

## 1. Existing repository topology

The repository is already a multi-subsystem research and engineering workspace:

| Area | Current location | Observed role |
|---|---|---|
| Legacy/general cognitive engine | laap/agi/ | causal reasoning, world model, self model, memory, autonomy, perception, safety, meta-cognition |
| Multimodal and realtime media | laap/multimodal_runtime/ | media/session contracts, streaming, perception fusion, output compiler, embodiment gateway |
| Realtime decision control plane | laap/realtime_cognition/ | ObservationEvent, temporal state, DecisionPolicy, ActionIntent proposal |
| Persistent temporal world | laap/world_model/ | entity/relation reducer, SQLite observation log, baseline predictor |
| Scientific cognition / MUG bridge | laap/scientific_runtime/ | discovery loop, swarm planning, execution, workers, evidence, learning |
| Mathematical research platform | laap_math/, formal/, docs/math/ | large research graph, formal mathematics, Lean, theorem and evidence workflows |
| Identity and consent | laip/ | identity and onboarding protocol surface |
| Brain / life integrations | aris_brain/, laap_brain/, hermes-integration/ | life runtime, adapters and integration entry points |
| Python fallback / native bridge | psi_core/, laap/rust_bridge.py | PSI core fallback and Rust bridge |
| External tool surface | mcp_server/ | MCP-facing integration |
| Frontend applications | web/laap-universe, web/laap-agent-client, web/laap-research-os | research visualization, agent client, research OS |
| Enterprise boundary | laap-enterprise/ | enterprise extensions |

This is a strong base: it already contains much of the strategic plan's
research, multimodal, identity, formal-verification and application surface.
The central engineering gap is not lack of modules; it is canonical ownership,
versioned contracts and end-to-end orchestration across them.

## 2. What already maps to the two architecture plans

### A. NEXUS perception and representation

Existing foundation:
- V4.4 Realtime Media Fabric and duplex session contracts.
- Multimodal perception frames and fused observations.
- Semantic event and artifact-reference conventions in V6.7.

Missing integration:
- A canonical adapter path from fused multimodal observations into the
  versioned ObservationEvent contract.
- A single schema/version policy for entity, state, relation, event, goal,
  action and trajectory objects.
- Production media transport, inference and backpressure need separate runtime
  deployment evidence; interface contracts alone do not prove those services
  are live.

### B. World State and World Model

Existing foundation:
- V6.7 temporal decision state.
- V6.8 persistent TemporalWorldModel and SQLite observation replay.
- A separate legacy world-model implementation under laap/agi/.

Required convergence:
- PersistentWorldModelRuntime should be the canonical event-sourced world-state
  reducer for the new runtime path.
- Legacy world-model APIs should be adapted, not silently duplicated.
- Learned dynamics, causal evidence, action-conditioned simulation and
  prediction calibration must be separate capabilities behind explicit
  interfaces; constant-velocity extrapolation is only a baseline.

### C. Cognitive Runtime and Agency

Existing foundation:
- Realtime decision policy and action-intent proposal boundary.
- Scientific discovery orchestration, worker fabric and execution boundaries.
- Legacy autonomy, self-model, safety and meta-cognitive components.

Missing integration:
- One lifecycle state machine for persistent tasks, checkpoints, cancellation,
  scheduling, verification and reflection.
- A persistent Agency state model for identity, goals, commitments, constraints
  and delegations.
- A single policy/capability authorization contract between proposed actions
  and all execution adapters.

### D. Memory Fabric and trajectory learning

Existing foundation:
- Legacy memory implementations, multimodal memory store and scientific
  memory bridge.
- MUG/scientific trajectory and evidence-related records.
- V6.8 append-only normalized observation log.

Convergence requirement:
- Do not let each subsystem become an independent source of truth.
- Establish one provenance-aware memory facade with episodic, semantic,
  procedural and working-memory adapters.
- Promote experiences only after evidence checks, conflict detection, privacy
  filtering and explicit retention policy.
- Trajectory is the durable learning unit; model-weight updates remain a
  separately versioned training operation.

### E. Research / MUG

Existing foundation:
- A substantial laap_math tree, formal/Lean assets, research docs and tests.
- Scientific runtime already contains discovery, swarm, execution, workers,
  evidence bridge and learning components.

Required integration:
- MUG remains a specialized scientific cognitive domain, not a second generic
  Agent Runtime.
- Generic NEXUS trajectories should reference research cycle IDs, evidence IDs,
  formal theorem IDs and artifact digests.
- Only formally checked or otherwise explicitly verified evidence may be
  promoted to trusted theorem/knowledge status.

### F. One Brain · Many Bodies

Existing foundation:
- Multimodal embodiment gateway, media session contracts, LAIP identity surface,
  MCP integration and frontend clients.

Missing integration:
- Versioned Body Manifest and capability registry.
- LNP control/semantic/media/bulk plane separation, authentication and replay
  protection.
- Capability negotiation, offline synchronization, conflict resolution and
  conformance suites for Android/PC/Jetson/robot adapters.
- Hardware safety reflexes remain local; cloud cognition must not become a
  hard-real-time controller.

## 3. Architectural debt and risks found

1. Multiple brain/runtime entry points exist: laap/agi, aris_brain,
   laap_brain, PSI core and scientific_runtime. Their canonical ownership and
   lifecycle boundaries need an explicit map.
2. Multiple world-model and memory implementations coexist. Without adapters
   and authority rules, state divergence and duplicated persistence are likely.
3. Naming is inconsistent across documentation: README expands LAAP as Living
   Agent Application Protocol, while the strategy uses LAAP as the overall
   Digital Life Infrastructure and LNP as the Brain/Body/World event protocol.
   The public vocabulary should be normalized without breaking compatibility.
4. License metadata needs maintainer resolution before a broad reorganization:
   pyproject.toml declares BUSL-1.1; LICENSE is Apache-2.0; LICENSING.md defines
   a layered policy and does not explicitly map the new laap/nexus_runtime path.
   This phase does not change license files or make a legal interpretation.
5. CI is split between Math Research OS and MUG Production workflows. MUG CI
   runs Python tests and the research frontend build, while no dedicated
   integration conformance workflow was identified for media → cognition →
   world → policy → body.
6. Existing repository version metadata and V6.x architecture milestones use
   different versioning schemes. Keep package semver and architecture phase
   labels distinct and document their relationship.
7. README language about consciousness is partly qualified by a disclaimer,
   but the system architecture should consistently describe measurable
   persistent agency, identity, memory, self-model and safety invariants rather
   than claim subjective experience.

## 4. V6.9 integration delivered in this branch

V6.9 creates a narrow but real integration seam:
- UnifiedNexusRuntime composes V6.7 ObservationEvent, V6.8
  PersistentWorldModelRuntime and the existing DecisionPolicy.
- The V6.8 persistent world model is the sole authoritative world reducer in
  this new path; no second mutable temporal state is created.
- Optional predictions are explicitly marked as informational baseline output.
- SQLiteTrajectoryStore persists stage records with ordered sequence numbers,
  provenance and a SHA-256 hash chain.
- Decision output remains a proposal; this runtime has no actuator or external
  mutation capability.
- Trace payloads store event labels and opaque artifact references, not raw
  audio/video payloads or arbitrary event dictionaries.

This is an integration foundation, not a completed Digital Life OS. It does not
yet implement NEXUS-native multimodal model fusion, LNP networking, Body
Manifest registry, full Agency persistence, Memory Fabric consolidation,
World IR compilation, learned causal simulation, or live device execution.

## 5. Recommended convergence architecture

Keep the existing repository and migrate toward a canonical dependency graph:

protocols / schemas
    ↓
core representation + identity + capability contracts
    ↓
cognitive runtime + world state/model + memory + agency + policy
    ↓
model adapters / NEXUS bridge / specialist router
    ↓
media + tools + world compiler + research runtime + body adapters
    ↓
apps: LAAP Universe / Agent Client / Research OS / World Studio

The dependency direction must remain one-way. Apps must not import training
internals; model providers must not own user identity or long-lived goals;
bodies must not bypass policy; MUG must consume generic contracts through
adapters rather than reimplement them.

## 6. Delivery sequence after V6.9

| Phase | Focus | Acceptance gate |
|---|---|---|
| V6.10 | Canonical Nexus schemas, versioning and compatibility | schema validation, migration tests, contract fixtures |
| V6.11 | Media/perception adapters and event salience | live-stream integration, freshness, backpressure, replay tests |
| V6.12 | Agency Kernel + capability policy registry | least privilege, delegation expiry/revocation, human approval tests |
| V6.13 | Memory Fabric facade + MUG trajectory bridge | provenance, conflict handling, retention and evidence promotion |
| V6.14 | LNP + Body Manifest + device registry | identity handshake, capability negotiation, offline sync and conformance |
| V6.15 | World IR compiler + simulator adapters | deterministic simulation, pre/postconditions, artifact lineage |
| V6.16 | NEXUS expert bridge + evaluation harness | model routing, multimodal trajectory benchmarks, cost/latency reporting |

## 7. Production acceptance criteria

A subsystem is not production-ready merely because its classes and tests exist.
Each integration must demonstrate:
- unit, integration, end-to-end, failure-injection and safety tests;
- versioned schemas and forward/backward compatibility checks;
- durable event/trajectory replay and idempotent recovery;
- authorization, least privilege, human approval and revocation where needed;
- provenance and evidence for every important state transition;
- OpenTelemetry traces, metrics, structured logs and actionable alerts;
- latency, cost, memory and recovery benchmarks;
- deployment and rollback procedures;
- independent validation of model claims against reproducible task suites.

## 8. Decisions intentionally left open

- License scope for laap/nexus_runtime and the exact boundary between open,
  source-available and commercial components.
- Whether the eventual high-throughput LNP gateway is implemented in Rust or
  Go; Python remains suitable for the current control-plane prototype.
- The production event bus and database selection; current SQLite stores are
  local durable prototypes, not a claim of multi-node production storage.
- The canonical identity relationship between LAIP and the future LNP device
  identity/delegation model.

These are explicit architecture decisions, not details to guess in code.
