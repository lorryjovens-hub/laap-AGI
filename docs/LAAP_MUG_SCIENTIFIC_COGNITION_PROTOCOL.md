# LAAP ↔ MUG Scientific Cognition Protocol v1

## Responsibility boundary

LAAP owns:
- identity
- agency
- physiology
- multimodal/environmental perception
- interaction
- authorization
- embodiment
- external action

MUG owns:
- mathematical world model
- scientific memory
- hypotheses
- proof
- experiments
- evidence
- capability causal graph
- research swarm
- publication

## Event flow

LAAP perception → ResearchSignal → MUG DigitalResearchLife → scientific cognition → bounded ActionIntent → LAAP authorization/worker → result → Evidence Kernel → memory/capability update → LAAP life state.

## Safety invariant

MUG never receives implicit authority to perform external side effects. It produces research intents and evidence; LAAP remains the agency and authorization boundary.

## Identity invariant

A life_id is the stable cross-system identity key. MUG research state must remain attributable to that identity and every research event must preserve provenance.

## Next protocol versions

v1.1: signed events and correlation IDs.
v1.2: bidirectional event stream.
v1.3: multimodal perception envelopes.
v2.0: distributed digital-life federation.
