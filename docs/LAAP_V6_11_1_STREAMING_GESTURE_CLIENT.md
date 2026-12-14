# LAAP V6.11.1 — Gesture-aware Multimodal Client Interaction Layer

## Scope

This increment advances the client interaction layer alongside the realtime media path. It does not claim that the server-side streaming scheduler, WebRTC media transport, or actuator execution is complete.

## Client experience

- Reworks `web/laap-agent-client` into a responsive NEXUS cockpit with cognitive presence, perception sensor, multimodal visualization modes, live event stream, trusted UI renderer, and command dock.
- Retains the existing full-duplex WebSocket, ASR/TTS, audio graph playback, UI IR renderer, and motion compiler integration.
- Adds client-side projections for overview, modality counts, world-state schematic, and event trajectory. These are explicitly presentation projections, not authoritative world state.

## Google MediaPipe gesture interaction

Uses Google's MediaPipe Tasks Vision Gesture Recognizer for local browser inference:
- WebAssembly vision runtime and Gesture Recognizer task model.
- GPU delegate with CPU fallback.
- One-hand tracking, bounded inference cadence, score threshold, 650 ms dwell, and 1.3 s cooldown.
- Only three non-destructive navigation gestures are mapped:
  - `Open_Palm`: toggle HUD overlays.
  - `Victory`: cycle visualization mode.
  - `Pointing_Up`: cycle visualization mode.
- No gesture can send a message, authorize an action, execute a tool, or control a physical device.
- Camera permission is explicit and browser-managed. Gesture inference runs locally; video frames are not sent to the NEXUS WebSocket by this module.
- Gesture recognition requires a secure context (HTTPS or localhost), camera access, and model/WASM assets reachable from the browser.

## Important boundaries

- The gesture adapter is a local client interaction adapter, not a server-side perception contract.
- No custom gesture training, multi-user calibration, gaze/pose fusion, or device-specific body tracking is included.
- The world-state visualization is schematic until bound to a typed NEXUS world-state projection API.
- The client retains existing runtime endpoint assumptions; deployment routing and authentication remain deployment concerns.

## Validation

CI must run the client build/typecheck and the repository's Python/formal suites. This PR does not claim those suites pass until the corresponding GitHub Actions checks complete.
