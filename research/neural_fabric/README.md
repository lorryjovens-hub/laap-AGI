# LAAP Neural Fabric V0.5 integration boundary

Status: draft, opt-in research component. This PR only includes independently authored data contracts and their standalone tests. It does not replace main's AGI runtime or publish the supplied local archives.

Architecture: host adapters -> normalized, namespaced observations -> one candidate durable CognitiveKernel -> governed planning and execution. Aris, V4, PsiLang, device and CSF projections have no authority to mutate policy or run tools. Only a trusted host may call this module. CSF verification is injected; the host must verify signatures, sender, chain, freshness, and bind the ingress sequence, capture time and epoch to verified data. This is not network authentication or cryptography. Host input is trusted; do not expose directly to untrusted callers.

The separate local candidate contains the 0.2.0 event-sourced kernel, V0.1–V0.5 experimental fabric and integrated regression test. The upstream candidate and GPL-3.0 snapshot are not published here pending provenance/license review and integration decisions. No claim of JEPA, learned multimodal semantics, real device validation or consciousness.

## Reproduce standalone contract tests

```sh
python -m unittest discover -s research/neural_fabric -v
```

Local validation: 4 standalone contract tests passed. The candidate kernel's local pytest log reported 1081 passing tests, including integrated eight-source synthetic observation, duplicate rejection and restart replay. Those results are not results of this repository's main branch or its CI.

## Merge gates

- Verify artifact provenance, rights and dependency licenses before importing any candidate modules (especially GPL-3.0 versus BUSL-1.1).
- Resolve competing state stores; retain a single durable writer.
- Authenticate device identities, enforce host-side grants, bind signed CSF metadata, validate clock and epoch, and retain fail-closed action recovery.
- Integrate the actual Aris, V4, PsiLang and client providers; synthetic mappings are not provider integration.
- Verify all main and candidate regression suites, end-to-end hardware/provider tests, CI and review.
