# LAAP V6.11.3 — Unified Realtime Cognitive Loop

## Scope

V6.11.3 connects the bounded V6.11.2 semantic duplex scheduler to the canonical
NEXUS observation → world-state → decision cycle. It also defines a typed
client projection for live world state and decision proposals.

## Runtime path

```text
WebSocket /v1/duplex
  -> bounded envelope validation
  -> priority StreamingCognitiveScheduler
  -> RealtimeCognitiveConsumer
  -> ObservationEvent (canonical V6.7 contract)
  -> PersistentWorldModelRuntime (SQLite WAL event log + reducer)
  -> UnifiedNexusRuntime
  -> cognitive.state + decision.proposed
  -> NexusLiveState client projection
```

The production Brain API startup creates persistent world and trajectory
databases under `STATE_DIR`. Tests and embedded deployments may inject a
`UnifiedNexusRuntime` through `create_app(nexus_runtime=...)`.

## Input contract and modality boundaries

- Text: bounded text content.
- Microphone: transcript semantics only (`metadata.semantic=true` and a
  `text` or `transcript` field). Raw audio transport/ASR is not implemented
  by this semantic WebSocket.
- Camera, screen, sensor: allowlisted semantic entities, relations, events,
  confidence, timestamps and opaque artifact references only.
- Raw image/audio/video bytes, base64 blobs, tensors and embeddings are not
  accepted into the cognitive event plane.
- Every modality has its own session-scoped source sequence.
- Interrupt cancels queued streams and rotates the session namespace. The new
  epoch therefore cannot collide with durable source-sequence state.

## Output contract

- `input.scheduled`: scheduler accepted and dispatched the semantic chunk.
- `cognitive.state`: authoritative world version, entity/relation projection,
  transitions and observation-applied flag.
- `decision.proposed`: policy decision payload. An ActionIntent remains a
  proposal and is never executed by this path.
- `cognitive.error`: bounded error envelope when NEXUS processing fails.

The client `NexusLiveState` store maintains connection state, latest world
projection, latest decision, sequence watermark and cognitive error count.

## Safety and lifecycle

- The Brain API owns the injected runtime lifecycle when one is supplied to
  `create_app`; cleanup closes the SQLite world and trajectory stores.
- NEXUS processing runs off the asyncio event loop via `asyncio.to_thread`.
- No tools, actuator calls, device commands, or external side effects are
  reachable from this consumer.
- The baseline DecisionPolicy only emits bounded proposals or defer/no-action
  results. Human confirmation and the Agency Kernel remain separate stages.
- The WebSocket endpoint still requires an authenticated, origin-restricted
  gateway before exposure beyond a trusted local environment.

## Explicit non-goals

This increment does not implement raw WebRTC/RTP media transport, streaming
ASR/TTS providers, learned audiovisual fusion, distributed session storage,
cross-process scheduler recovery, or autonomous action execution. The
microphone path accepts transcripts; it does not claim to transcribe audio.

## Validation

New tests cover semantic-to-NEXUS conversion, bounded input validation,
world-state/decision event emission, and raw microphone rejection. CI status
must be read from the PR's current head commit; no local execution is implied.
