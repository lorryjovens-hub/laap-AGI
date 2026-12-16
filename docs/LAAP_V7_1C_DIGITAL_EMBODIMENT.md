# LAAP V7.1c — scoped digital embodiment

## Delivered scope
An actual local Tk scratchpad with two safe semantic controls (plain text and
checkbox); an offline deterministic provider; optional explicit OpenAI Responses
intent route; manual one-shot visible-region PNG capture; frame deduplication;
and a typed bridge to the existing V7.0b action journal. This is not a universal
Windows UI Automation/macOS AX/AT-SPI driver. No global mouse, keyboard, shell,
filesystem, external software or physical actuators are exposed.

```mermaid
flowchart TD
  A[Local user intent + scoped semantic tree] --> B[Mailbox / scheduler]
  B --> C[Approved provider route]
  C --> D[Typed proposal with source/sequence/generation]
  D --> E[Host validates exact capability and arguments]
  E --> F[User sees actual effect and approves once]
  F --> G[Same resource revision? Fresh runtime frame]
  G --> H[Short grant + durable reservation]
  H --> I[Local widget compare-and-set]
  I --> J[Widget postcondition / receipt]
  K[Pause or new intent] --> E
  L[Explicit local screen crop] --> B
```

## Run
Requires Python 3.11+, Tk installed, and the existing LAAP import environment.
For the optional screen-crop button, install Pillow (on Linux, an X11 session
or supported Pillow capture environment). No screenshot is taken by default.

```sh
python -m laap.agi.realtime_desktop_tk
```

Type `text:hello` or `mark:on`, click Propose, inspect the displayed exact
effect, then click Approve. A manual widget edit after the proposal rejects
approval, even if the value changes back. Pause fences cognition and action;
Resume requires the existing action kernel to be clear of unknown outcomes.
The reference UI uses an in-memory journal; durable deployment requires
host-owned persistent journal storage and restart reconciliation.

Optional, only with consent to transmit scratchpad values and intent:
```sh
python -m laap.agi.realtime_desktop_tk --openai-model MODEL_ID --allow-remote-intent
```
The API key is read from OPENAI_API_KEY. Model ID is operator-configured.
The remote mode has no screenshot route and disables screenshot capture.
The default offline provider is a deterministic parser, not a trained model.

## Safety and limits
- Trusted UI owns registration, confirmation, grant and dispatch. Model cannot
  choose endpoints, inject revisions, approve actions or widen the capability
  allowlist. Only intent events may produce reviews; pixels are untrusted
  observations. No action occurs on inference completion.
- Review tokens are single-use, exact effect/version/generation bound and
  expiring. The fresh runtime observation is minted only if the original
  reviewed version still matches. Version revisions prevent ABA changes.
  The adapter compares-and-sets synchronously on the UI thread and verifies
  actual local widget variables. No atomicity claim for external applications.
- User-initiated capture reads the visible panel bounding box, not an isolated
  OS window. Occlusion and high-DPI coordinate mismatch are possible; do not
  capture sensitive content. No automatic capture, persistence or remote egress.
  Capture sampling deduplicates exact PNG hashes, not perceptual similarity.
- Tk capture and modal dialogs may block the event loop; this is a desktop
  reference integration, not a hard-real-time or full-duplex voice client.
- Test matrix exercises headless contracts. Separate Xvfb Linux job exercises
  actual Tk widget mutation and screenshot; Windows/macOS and real API latency
  must be tested separately. No full repository regression is claimed.
- Next: platform-specific authorized accessibility adapter, user-approved
  app selection, live provider smoke test, asynchronous screen pipeline,
  and full-duplex Realtime transport (V7.1d).
