# MUG V1.8 — Mathematical Research World

V1.8 turns the Mathematical Universe Graph into a research-world integration layer.

## Core path

`Research query -> retrieval -> formal theorem graph -> proof artifact -> MUG projection -> evidence -> research trace`

## Guarantees

- MUG mutations are copy-on-write: a failed batch cannot partially mutate the canonical graph.
- Every mutation carries an actor and base revision.
- Formal theorem declarations project into MUG without treating retrieval as proof.
- Lean kernel verification is the only source allowed to create verified Lean evidence.
- Evidence links retain source revision and formal environment identity.
- Research traces are append-only and hash chained for replay/audit.
- SQL persistence covers revisions, mutations, evidence links, traces and projection checkpoints.

## API

- `GET /api/v1/mug/world/{node_id}`
- `GET /api/v1/mug/theorems/{id}/proof-context`
- `GET /api/v1/mug/conjectures/{id}`

The existing snapshot/tile endpoints remain read-only.

## Trust boundary

`RAG/context -> support` is never equivalent to `kernel_verified`.

A MUG edge is structural context. A proof artifact is evidence. A Lean kernel result is the authoritative formal verification event.

## Next

V1.9 should connect the research queue, worker leases, research sessions, trace events and MUG mutations into one resumable multi-agent research execution loop.
