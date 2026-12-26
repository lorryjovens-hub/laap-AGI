# MUG V2.13 — Living Research OS

## Product thesis

MUG is not a dashboard. It is a Mathematical Intelligence Operating System.

The interface must expose the research loop as a living system:

`Mathematical Discovery → Formal Verification → Mechanism → Algorithm → Experiment → Evidence → Capability Delta → Research Memory → RSI → New Question`

## UX architecture

### 1. LAAP Identity Layer
- 3D/vector LAAP identity mark.
- Motion states represent idle, research, verification, experiment, RSI and error.
- No emoji or text glyphs for product icons; use a consistent vector icon language.

### 2. Research Command Center
- Command palette via Cmd/Ctrl+K.
- Global mathematical search.
- Research actions: explore, prove, benchmark, inspect frontier, start research.
- Keyboard-first navigation.

### 3. Living Cards
Cards are interactive research objects rather than decorative containers.
Each card can expose:
- current state
- real metrics
- evidence status
- active agents
- next action

### 4. Research Timeline
Expose an auditable sequence:
`Hypothesis → Proof → Experiment → Evidence → Capability → RSI`

### 5. Agent Presence
The UI should make active researchers observable:
- agent identity
- current goal
- current stage
- progress
- evidence
- memory
- next action

### 6. Mathematical Universe
The graph renderer must eventually be driven by real knowledge-graph data rather than static decoration.
The visual layer maps:
- entities → nodes
- relations → edges
- communities → clusters
- verification → state
- research activity → motion intensity

## Motion grammar

Motion is semantic, not ornamental.

- Discovery: outward expansion.
- Proof: progressive edge formation.
- Verification: closed-loop confirmation pulse.
- Experiment: baseline/candidate flow.
- Capability: metric morph and delta emphasis.
- RSI: cyclic orbital motion.

Respect `prefers-reduced-motion`.

## Runtime integration

Frontend observability consumes:
- `/api/v1/metrics`
- `/api/v1/research/jobs`
- `/api/v1/runtime/status`
- `/api/v1/research/autonomous/status`
- `/api/v1/research/autonomous/runs`

The production UI refreshes runtime state periodically and is designed for the next SSE/WebSocket event stream.

## Design system

Visual hierarchy:

`environmental light → glass layer → information layer → data layer → action layer`

Use:
- spatial liquid glass
- restrained cyan/blue accents
- high-contrast typography
- system/SF Pro style typography
- vector icons
- accessible focus states
- responsive layouts
- reduced-motion support

Avoid:
- emoji
- excessive neon
- decorative animation without semantic meaning
- static fake production metrics

## V2.13 engineering sequence

1. Consolidate CSS tokens and remove duplicated legacy rules.
2. Introduce typed frontend API client and unified error state.
3. Replace polling with SSE/WebSocket event stream.
4. Add Research Timeline backed by runtime events.
5. Add Agent Presence backed by research runtime.
6. Replace static universe visualization with graph data.
7. Add benchmark/capability live transitions.
8. Add visual regression and accessibility tests.
9. Add isolated worker scheduler and lease/heartbeat UX.
10. Connect the UI to signed evidence and research memory provenance.

## Safety boundary

The frontend never grants production mutation authority.
Research execution remains isolated from production systems.
Evidence and capability claims must remain auditable.
