# LAAP V7.1d — Realtime Duplex Engine (reference protocol)

## Implemented
- Native Realtime API WebSocket transport using host-owned aiohttp session,
  explicit operator-selected model/voice and consent. Mono 24 kHz PCM16LE.
- Server VAD with automatic generation and auto-interruption disabled, explicit
  response creation after commit, single response ownership, per-response nonce
  and generation fence. Full duplex at transport level: input can continue
  while output is queued or playing.
- Bounded playback buffer including one leased PCM chunk. Hardware must
  acknowledge actual playback, not just writes to a sound device. Stop hook
  must synchronously flush and report played portion of the outstanding lease.
  On unknown partial progress return zero (conservative truncation).
- Barge-in stops local playback, cancels the active response, truncates server
  conversation to the played duration, waits for terminal/truncation events
  before creating a new response. Old audio is rejected. Overflow interrupts,
  not silent loss. Unexpected protocol/tool events fail closed.
- Host hook can invalidate V7.1a cognition and V7.0b device grants. No voice
  data or transcript grants authority. No automatic dispatch or tools.
- Counters for input/output/played bytes, overflow, interruption, stale audio,
  response status, and request-to-first-audio milliseconds (not mouth-to-ear).

```mermaid
flowchart LR
  A[Host PCM source] --> B[WebSocket input buffer]
  B --> C[Server VAD / commit]
  C --> D[Explicit response request]
  D --> E[Response ID + generation fence]
  E --> F[Bounded PCM queue / lease]
  F --> G[Host speaker + played acknowledgment]
  H[Speech started / trusted interrupt] --> F
  H --> I[Cancel + truncate]
  H --> J[Optional host cognition / device takeover]
```

## Integration contract
Create Config(model, voice) with supported model identifiers. Use a trusted
aiohttp.ClientSession(trust_env=False) with TLS and explicit consent. In
connect_openai(...), launch one session.run() reader. Wait for state.ready
before appending raw PCM. Await every append; concurrent producer calls are
rejected. Poll state.pull() for a bounded playback lease on the same event
loop; await session.acknowledge(token) only after hardware confirms playback.
The synchronous stop callback must flush hardware and return partial played
bytes from the outstanding lease, or zero. Do not retain audio beyond the
lease or access it after interruption. Caller must cancel reader and close
session on shutdown. No retries or reconnection with stale audio.

This implementation intentionally does not open a microphone or speaker.
Device adapters, acoustic echo cancellation, remote image input, multimodal
time alignment, WebRTC, actual cloud credentials and live model latency
measurements are separate integration gates. Transport tests use fixtures.
The API endpoint and event schema follow public Realtime documentation:
- https://developers.openai.com/api/docs/guides/realtime-conversations
- https://developers.openai.com/api/reference/resources/realtime/client-events
- https://developers.openai.com/api/reference/resources/realtime/server-events

## Limits
One process/loop, one conversation, one assistant audio item per response.
Host playback callbacks must be nonblocking and truthful. Queue cap excludes
SDK/network/hardware buffers. Deadlines are cooperative; transport failure
requires new session. No measured Skydive parity or hard realtime claim.
Do not place API keys in frontends or store raw media in logs. Remote
processing requires consent and provider-side retention review.

CI covers deterministic protocol transitions, cancellation, bounded queues,
actual played-duration accounting, late response fencing, transport timeout,
and host takeover linkage using a fake transport. Existing reference and
Linux Tk/Xvfb tests remain enabled.

The hardened reducer remembers up to 4096 committed item IDs per session, rejects duplicate commits and repeated session configuration, and sends a truncation at most once per assistant audio item. An isolated aiohttp loopback test exercises actual WebSocket framing and concurrent input/output control; it does not contact OpenAI.
