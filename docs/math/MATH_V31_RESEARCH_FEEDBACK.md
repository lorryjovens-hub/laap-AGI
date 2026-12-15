# V3.1 — Research Result & Failure Feedback Loop

V3.1 closes the execution-to-knowledge loop:

`Job → Result → Evidence / Counterexample / Failure → ResearchTrace/Event → MUG/Memory → Frontier`

## Trust boundary
- Model output is never VERIFIED by this service.
- Successful work must carry evidence.
- VERIFIED is derived only from evidence already marked VERIFIED by an authoritative verifier.
- Counterexamples require explicit COUNTEREXAMPLE evidence.
- Failures are durable research knowledge and can be reused by frontier ranking.

## Next integration
The next hardening stage will persist result records transactionally with the event outbox, project verified evidence into MUG, update candidate state, and feed failure fingerprints into FrontierEngine so repeated dead ends receive deterministic penalties.
