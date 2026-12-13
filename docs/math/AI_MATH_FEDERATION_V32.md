# V3.2 AI Mathematics Federation

LAAP now has a dedicated ingestion boundary for public mathematical artifacts produced with frontier AI systems.

Sources currently modeled:
- OpenAI mathematics catalog and its evolving public GitHub repository.
- Anthropic formal-math repository.
- Anthropic Zeta23 Lean formalization.
- Public RH/GRH Lean mirror used for preservation and independent verification.

## Trust model

A published claim is not automatically a LAAP theorem.

Verification levels:
CLAIMED -> MACHINE_CHECKED -> INDEPENDENTLY_CHECKED -> EXPERT_REVIEWED -> ACCEPTED

The RH/GRH artifact is preserved as a research artifact with independent machine-check evidence, but LAAP must retain the distinction between machine verification and mathematical community acceptance.

## Ingestion pipeline

source revision
-> raw artifact
-> canonical artifact
-> claim extraction
-> theorem/problem entities
-> dependency graph
-> formal artifact
-> verification audit
-> research hypothesis
-> frontier ranking

OpenAI's public catalog is especially important: its repository currently contains hundreds of manuscripts grouped into result families and includes Lean formalizations for many results. The repository itself explicitly warns that some unformalized results may contain issues and describes the collection as raw research data.

## High-priority artifacts

1. Claude + Levent Alpoge: RH / GRH for Dirichlet L-functions.
2. Claude: 67.2% of zeta zeros on the critical line.
3. Claude: complete computer-checked Fermat's Last Theorem.
4. OpenAI: Navier-Stokes result and Lean formalization.
5. OpenAI: quasi-Riemann hypothesis / zero-free region.
6. OpenAI: local smoothing, with implications for Kakeya and Stein restriction.
7. OpenAI: ETH is false.
8. OpenAI: VP != VNP.

The federation intentionally stores these as typed research artifacts. It does not silently promote any result to VERIFIED.
