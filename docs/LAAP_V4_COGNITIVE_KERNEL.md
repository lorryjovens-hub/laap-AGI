# LAAP V4 Cognitive Kernel

LAAP is the persistent digital-life and agency layer. MUG is the scientific cognition layer. The Cognitive Kernel is the runtime boundary between them.

## Runtime

Perception → Attention → Self/World Model → MUG research cognition → Goal evaluation → Deliberation → Authority Gate → Worker → Evidence → Learning → Reflection → Memory.

## Authority

MUG may generate research intents, but it never receives implicit authority for external side effects. Actions such as deployment, purchases, transfers, publication, device control and production mutation require LAAP authorization.

## Event contract

All cross-layer events carry life_id, event_id, correlation_id, source, payload and a deterministic digest. This creates the basis for signed, durable and distributed LAAP↔MUG events.

## Production path

The next implementation stage should replace the in-process bus with a durable event log adapter and connect accepted evidence to capability/memory updates. External action authorization should be backed by LAAP policy rather than a local boolean.
