# LAAP V6.7 — Realtime Cognitive Decision Fabric

## Objective

Move LAAP from a collection of realtime media and scientific-runtime components
toward a measurable perception-to-decision control plane. This is not a claim
that a single model is generally intelligent. V6.7 establishes stable interfaces
for temporal state, bounded decisions, and observable action proposals.

## Runtime path

`Sensor / Screen / Browser / Robot Adapter`
→ `Realtime Media Fabric`
→ `Perception Adapter`
→ `ObservationEvent`
→ `TemporalWorldState`
→ `DecisionContext + DecisionPolicy`
→ `DecisionResult / ActionIntent`
→ `LAAP Authorization + Worker Boundary`
→ `Environment Feedback`

Raw audio/video remains in the media plane. The cognitive plane consumes
normalized semantic observations and opaque artifact references.

## Core contracts

- ObservationEvent: source, modality, event time, sequence, semantic entities,
  relations, events, confidence, and artifact references.
- TemporalWorldState: versioned world snapshot with per-source sequence guards,
  bounded entity/relation/event collections, and confidence.
- DecisionContext: explicit goal, risk tolerance, urgency, and allowed action
  types.
- ActionIntent: a proposal with rationale, confidence, risk, and confirmation
  requirement. It is not an authorization.
- DecisionResult: proposed/defer/blocked/no_action with reasons and state version.

## Safety and correctness invariants

1. Duplicate and out-of-order source events do not mutate state.
2. State memory is bounded; stale state causes defer, never speculative action.
3. Confidence and risk are validated at ingress and decision time.
4. Goal policy constrains allowed action types.
5. V6.7 emits proposals only. It cannot call devices, browsers, APIs, wallets,
   messaging systems, or production mutation paths.
6. Any future executor must pass through the existing LAAP authorization,
   worker, sandbox, evidence, and audit boundaries.
7. Raw media is not copied into the cognitive event payload.

## Latency architecture

The interface supports three scheduling classes without hard-coding model
latencies into correctness:

- Reflex lane: deterministic rules and small policies for urgent, bounded
  reactions.
- Interactive lane: perception enrichment and task-level decision.
- Deliberative lane: MUG reasoning, research planning, causal analysis, and
  long-horizon optimization.

The lanes should share versioned state and cancellation semantics. A slow
deliberative result must not overwrite a newer reflex decision.

## Next integration steps

- Connect WebRTC/media events and streaming VLM/ASR adapters to ObservationEvent.
- Add a version-aware attention and event-salience service.
- Connect DigitalResearchLife goals and reflection through explicit adapters.
- Add policy registry, decision trace persistence, and replay.
- Add real-time dashboard telemetry for observation age, state version, queue
  delay, decision latency, deferrals, and human-confirmation rates.
- Build evaluation suites for temporal consistency, event detection, action
  calibration, interruption, and end-to-end latency.

## Non-goals

This release does not claim production VLM inference, WebRTC deployment,
robot/device control, consciousness, or benchmark superiority over Ora. Those
claims require reproducible integrations and independent evaluation.
