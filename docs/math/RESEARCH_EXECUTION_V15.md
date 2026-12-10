# LAAP Mathematical Research OS V1.5

V1.5 adds a durable research-execution substrate on top of V1.4.

Research flow:

Research Session -> Research Job -> durable worker/run -> Research Intelligence -> Graph/Formal RAG -> verification -> Evidence Bundle -> Citation/Evaluation.

Trust boundary:
- job state is not proof;
- evidence is not proof unless it originates from a trusted verifier;
- retrieval cannot promote truth;
- long-running execution must happen in workers, not HTTP handlers;
- metrics are observability data, not mathematical evidence.

Production adapters still required:
- authenticated identity/RBAC;
- queue and worker leases;
- distributed idempotency;
- OpenTelemetry exporter;
- vector index;
- signed evidence manifests;
- visualization tiles.
