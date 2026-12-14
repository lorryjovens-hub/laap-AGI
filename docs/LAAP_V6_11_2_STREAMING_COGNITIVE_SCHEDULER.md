# LAAP V6.11.2 — Streaming Cognitive Scheduler

## Objective

Introduce a bounded, cancellation-aware scheduling primitive for realtime media and semantic event streams. The scheduler is a reusable runtime primitive; this increment does not claim to deploy a WebRTC SFU, media codec pipeline, ASR/TTS provider, or production streaming gateway.

## Duplex transport integration

The Brain API exposes a WebSocket endpoint at `/v1/duplex`. It accepts bounded semantic input envelopes, schedules them, and emits `input.scheduled` acknowledgements. The NEXUS client now targets this endpoint by default on port 11530; deployments can override it with `NEXT_PUBLIC_LAAP_WS_URL`. The browser transport adds bounded `bufferedAmount` checks and exponential reconnect attempts; rejected sends are surfaced to the UI instead of being silently queued without limit. The endpoint deliberately does not claim to run a cognition provider or return generated assistant output. Camera/screen payloads on this semantic socket must be structured semantic projections; raw frames are rejected and belong on a separate WebRTC media plane. This development endpoint has no built-in user authentication and must remain behind an authenticated, origin-restricted gateway before any non-local deployment.

## Scheduling model

Priority order (highest first):
1. CONTROL — interruption, cancellation, session state and safety signals.
2. INTERACTIVE — direct operator interaction.
3. AUDIO — conversational audio and speech-related chunks.
4. VIDEO — camera and screen frame chunks.
5. BULK — non-urgent transfers and background artifacts.

When the bounded queue is full:
- Video frames are the first eviction/drop candidates.
- Incoming video is dropped rather than blocking the realtime producer when no queued video can be evicted.
- Bulk traffic is shed under pressure.
- Control, interactive and audio producers wait for capacity up to a configurable timeout; they are not silently discarded.
- A bounded high-priority burst prevents video starvation.

## Timebase and ordering

- Per-stream sequence numbers must increase strictly.
- `MediaClockAligner` estimates receiver-relative offsets with an EWMA and guarantees monotonic aligned timestamps per stream.
- Extreme clock offsets are rejected.
- Alignment is a scheduling aid, not a replacement for precise RTP/RTCP clock synchronization.

## Cancellation and lifecycle

- Cancelling a stream removes queued chunks and rejects subsequent submissions.
- Explicit reset creates a fresh sequence epoch.
- Closing the scheduler wakes blocked receivers and producers.
- Default close discards queued media; drain mode allows already-queued chunks to be received before EOF.

## Observability

The snapshot exposes accepted/delivered counts, video and bulk drops, video and bulk evictions, cancellation and sequence rejections, queue depth, high-water mark, and mean queue wait.

## Safety and data boundaries

The scheduler transports bounded chunks and does not authorize tools, device actions, or side effects. Raw media remains on the media edge; downstream semantic projection remains the responsibility of the V6.11 Realtime Media Intelligence adapter.

## Validation

The new async unit tests cover priority, overload policy, producer backpressure, cancellation/reset, ordering, shutdown, clock alignment, and starvation prevention. CI/build status must be read from GitHub Actions before merge; local execution is not claimed by this change.
