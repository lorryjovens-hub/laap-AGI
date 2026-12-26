# Cognitive Kernel: transport and routing hardening

Baseline: main 5604260419f6f202cba4766edcfb1483c7178bda. The global cognitive state bus and Aris output
router have separate responsibilities; neither is replaced by this patch.

## Changes

- Bound signed sync frames to 8 MiB, read header/signature/payload exactly under
  one monotonic five-second deadline, reject incomplete messages before routing.
- Stop logging ephemeral HMAC secrets. Rotate any previously logged key where
  applicable; production trust must use provisioned credentials.
- Use same-directory atomic mailbox replacement and per-instance routing lock.
- Reject equal/older cycle replies and return no engine output on timeout.
- Resolve AGI output relative to the router instance's state directory.

## Remaining correctness boundaries

The legacy mailbox is not a multi-process queue. A strictly greater PSI cycle
does not prove that the current request produced that state; independent ticks,
external writers and restarts remain ambiguity sources. Full request ID echo,
engine epoch, per-agent ownership/fencing, bounded durable receipts and
authenticated CSF integration need coordinated producer/consumer migration.
Do not treat the HMAC peer protocol as a public-facing authenticated service:
shared keys do not bind individual peer identity, replay protection is bounded,
and transport confidentiality is not provided. Large syncs require pagination
before production rollout; peers must agree on the frame size limit.
No physical execution, model training or deployment is changed.

Run dependency-light regressions:
```
python -m unittest discover -s tests -p test_cognitive_transport_hardening.py -v
```

A failed/unknown CI result is not an acceptance pass. Full integration testing
must exercise the actual PSI producer and the existing Hardware Client CSF journal.
