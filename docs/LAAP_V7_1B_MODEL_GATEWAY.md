# LAAP V7.1b — Multimodal Model Gateway

## Architecture and trust
V7.1a mailbox -> scheduler -> exact body/source/modality route -> bounded
provider attempts -> completed structured observation/proposal -> scheduler
generation fence -> trusted host -> V7.0b action authorization.
No model is permitted to register a route, choose an endpoint, mint authority,
or automatically dispatch. The host must independently validate and bind the
fresh action frame and obtain any required confirmation. A proposal is not
permission. Never treat transcribed or screen text as an authenticated command.

## Implementation
- Streaming provider protocol and immutable typed result with source, sequence,
  generation and provider provenance. Strict JSON validation rejects duplicate
  keys, nonfinite values, extra fields, invalid capability names and oversized
  arguments; no partial result exits the gateway.
- Ordered host-configured routes support modality-specific fast/deep providers.
  Per-provider concurrency, attempt limits, per-attempt deadline, total requested
  output token budget, output byte ceiling, failure circuit and half-open probe.
  No unbounded queues, automatic HTTP retries or implicit cross-provider egress.
- Actual asynchronous HTTPS adapters for OpenAI Responses (text/PNG/JPEG,
  SSE streaming) and completed WAV transcription. No embedded model ID or key;
  configure model IDs and a trusted aiohttp session explicitly. SSE requires
  terminal completion; truncated streams cannot become a proposal.
- File transcription is observation only, not full-duplex audio or Realtime
  API. Audio billing/input tokens and provider-side memory are not bounded by
  the output token budget; configure provider quotas and explicit data consent.
- Fixed URLs, no redirects, store=false for Responses. Provider retention and
  external processing still apply. Routes must be approved for each body/source
  and provider, including fallback. Never route screen/audio by default.
- A blocking or cancellation-resistant provider requires process isolation;
  Python asyncio deadlines are cooperative. Circuit state is in-memory only.
  Output schema is not a guarantee of factual correctness or safety.

## Host wiring (after consent and model configuration)
```python
import aiohttp
from laap.agi.realtime_gateway import Gateway, OpenAIResponses, OpenAITranscription
from laap.agi.realtime_media import Modality

# Use a host-owned aiohttp.ClientSession with timeout and trust_env=False.
# Keys must come from host secret storage, never model context or repository.
# gateway.register("vision", OpenAIResponses(session, key, vision_model))
# gateway.register("audio", OpenAITranscription(session, key, transcription_model))
# gateway.route("desk", "screen", Modality.VISION, ("vision",))
# gateway.route("desk", "mic-clip", Modality.AUDIO, ("audio",))
# await scheduler.serve(gateway.handle, trusted_proposal_sink)
```

## Verification
The existing Python 3.11–3.13 CI loads the three reference modules and runs
unit and integration-contract tests with deterministic fake providers and
HTTP response fixtures. No secret, real API call, live device or billing
is required. This validates wire parsing and integration boundaries, not live
model quality or latency. Run a consented live smoke test and full package
regression before production.

## References
- https://developers.openai.com/api/docs/guides/streaming-responses
- https://developers.openai.com/api/docs/guides/images-vision
- https://developers.openai.com/api/docs/guides/speech-to-text

## Next
Native Realtime audio session and interruption transport, authenticated capture
adapter, host proposal-to-action bridge and actual desktop semantic execution.

Cancellation translated into an ordinary provider exception must not trigger fallback or additional egress. Refusals and incomplete responses are rejected even if preceding deltas form a valid proposal. Tests cover both cases.
