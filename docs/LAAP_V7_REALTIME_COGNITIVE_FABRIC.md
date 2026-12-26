# LAAP V7 Realtime Cognitive Fabric — experimental reference slice

Research basis: [OpenAI Skydive launch, 2026-12-14](https://openai.com/index/meet-skydive/) and [system card appendix](https://deploymentsafety.openai.com/gpt-6-1-terra/skydive). Same-model latency comparison motivates harness experiments, but does not identify model topology.

## Boundaries
The existing CognitiveBus remains the owner of cognitive state. This module is an action-side reference runtime; it is not a new brain. It implements latest observation, deadline and epoch checks, expiring per-body capability grants, schema validation, per-body serialization, durable action-ID reservation, explicit verification, takeover cancellation, and optional CognitiveBus event forwarding. It does not implement speech/vision transport, a model provider, real GUI drivers, distributed auth or robot control.

```mermaid
flowchart TD
    A[Trusted observation source] --> B[Latest frame]
    C[Model proposal] --> D[Action dispatch]
    B --> D
    E[Trusted host grant] --> D
    D --> F[Durable journal reservation]
    F --> G[Bounded capability adapter]
    G --> H[Postcondition verification]
    H --> I[Receipt / cognitive bus]
    J[Human takeover] --> D
    J --> G
```

## Run locally
```sh
python -m laap.agi.realtime_fabric
python -m unittest discover -s tests -p test_realtime_fabric.py -v
```
Requires Python 3.11+ and the existing package import environment. The example uses only an in-memory simulated body and standard-library runtime. No credentials or external service are required.

## Integration contract
Only a trusted host registers adapters and grants capability access. A model proposes actions using a host-minted observation, never supplies authority. Route voice/vision to observations, canonicalize Intent IR, and emit minimal receipts to CognitiveBus. Keep media outside the action journal. Use one active runtime per database; IDs do not give exactly-once external effects. An unknown result requires host reconciliation; never replay automatically. Adapter cancellation is cooperative; physical controllers require independent local interlocks and epoch fencing. Do not expose this module directly as an unauthenticated network API.

## Next gates
1. Test within existing import environment, benchmark same model / different harness.
2. Implement authorized desktop Accessibility/API adapters with allowlisted app scope; reject arbitrary shell.
3. Add realtime media transport and provider adapters with backpressure and interruption.
4. Add authenticated device relay, signed scoped capabilities and persistent control epochs.
5. Add shadow mode, fault injection and physical simulation before any real actuator pilot.


## V7.0b: durable recovery and resource-version binding

- The SQLite body_control table owns monotonic control incarnations; each body registration advances the epoch, including after restart. Pauses survive restart, and no grant survives process restart.
- Pending reservations become unknown on journal reopen. A body with unresolved effects cannot resume or obtain grants. A trusted host may record an evidence reference and one of effect_observed, no_effect_observed, compensated. This records an attestation, not independently proven truth. Reconciliation never automatically retries the action.
- Action proposals bind the exact state_ref of the observation. A capability may supply a trusted live resource-version probe. A committed attempt consumes its observation; subsequent actions require newly observed state.
- The optional probe is not an atomic compare-and-swap at an external device. Production adapters must enforce resource preconditions and epoch fencing at the actual effect boundary. The runtime remains single-process with one active owner per database; there is no distributed lease, cryptographic identity or hard-real-time guarantee.
- The legacy V7.0a journal schema is migrated additively on open; do not downgrade after creating recovery records. The host must retain evidence outside the journal under its own access and retention policy.

Observation sequence high-water marks remain in memory for the entire control incarnation even when a frame is consumed; only a new control epoch allows sequence reset. Old proposals from previous incarnations are rejected by the durable epoch.
