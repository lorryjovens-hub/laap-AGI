# LAAP V7.1a — Realtime multimodal data plane

## Status and scope
A bounded, single-loop reference data plane, not a real media codec, network
server or native multimodal model. The existing CognitiveBus owns cognitive
state; the V7.0b action kernel owns authorization and dispatch. V7.1a moves
untrusted sensor bytes and delivers time-bounded model proposals only.

```mermaid
flowchart LR
  A[Trusted local capture adapters] --> B[Per-body mailbox]
  B --> C[Fair scheduling and age gate]
  C --> D[Async provider interface]
  D --> E[Generation and deadline fence]
  E --> F[Trusted proposal sink]
  F -. explicit host validation .-> G[V7.0b action runtime]
  H[Trusted interrupt] --> B
  H --> E
```

## Contracts
- Register a finite set of sources. Audio and intent use bounded FIFO, with
  explicit backpressure; the producer must pause/retry or record a discontinuity.
  Vision and telemetry use latest-value coalescing. Every admitted event has
  a source sequence, immutable bytes, local monotonic capture/receipt times,
  body scope and expiry. No remote timestamp is trusted as a local clock.
- Per-source capacity plus global event and byte budgets bound queued payloads.
  One additional provider input can be in flight; provider buffers and Python
  object overhead are outside this bound. Expiration is explicit and counted.
  Round-robin is by registered source, not weighted urgency.
- Sequence high-water survives discard and interruption. It is in-memory, not
  a distributed replay defense; a newly constructed mailbox is a new stream
  incarnation. Only a trusted host registers sources.
- One provider in flight per body; independent mailboxes permit concurrent
  bodies. Ingestion and execution must share one asyncio loop. Provider and
  sink must be nonblocking. Timeouts/cancellation are cooperative; a provider
  that never returns requires process isolation in the next stage.
- Trusted interruption increments generation, clears backlog and requests
  cancellation. A late model result cannot cross the generation/deadline
  gate. This does NOT revoke V7.0b device grants; for human takeover the host
  must also invoke Runtime.takeover. No payload can invoke takeover or grant.
- Payloads are never persisted here. Production capture requires consent,
  redaction, encryption, retention limits and authenticated transport.
- Metrics are cumulative counters without raw media. The clock is injectable
  for deterministic age tests. No performance or Skydive parity is claimed.

## Validation
Run the standalone matrix workflow, or with repository dependencies installed:
`python -m unittest discover -s tests -p 'test_realtime_*.py' -v`.

The tests cover bounded bursts, budget accounting, coalescing, FIFO retry,
fairness, expiry, replay, close/wakeup, invalid inputs, provider failure,
sink failure, timeout, generation fencing and single-provider concurrency.

## Next gates
V7.1b: typed provider adapters (audio/vision/deep reasoning), bounded provider
output and circuit breakers; V7.1c: authorized local screen capture and safe
semantic adapters; V7.1d: duplex audio, explicit discontinuity handling,
interrupt-to-stop integration and measured latency. Add full package
integration regression, process isolation and multi-body load tests before
deployment.


The expiry fast path skips scanning until the earliest known expiration.
The provider scheduler uses Python 3.11+ asyncio timeout scopes and checks
parent cancellation before publishing. Cancellation of the serving task
also fences the generation and discards queued work. The test suite exercises
independent body scheduling and proves that media proposals alone cannot
authorize a V7.0b simulated action. The integration test is not a live device
or model integration.
