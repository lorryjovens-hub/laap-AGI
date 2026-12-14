# LAAP V4.1 Multimodal Output

LAAP now has a provider-neutral multimodal output layer.

## Modalities

- text
- speech
- image
- video
- UI state
- structured output

The output router performs policy validation, deterministic artifact hashing, capability discovery, and durable persistence. Speech/image/video renderers produce **generation-ready descriptors** rather than pretending media was synthesized when no provider is configured.

## Runtime flow

`Cognitive Result → Output Request → Output Policy → Modality Router → Renderer/Provider Adapter → Artifact → Digest → Persistent Output History`

## Safety

Multimodal output is presentation, not authority. The output policy explicitly rejects external side effects. Device control, financial actions, deployment, messaging, and other external mutations remain behind LAAP authorization and worker boundaries.

## Provider architecture

The repository exposes stable renderer contracts so production providers can be attached without changing the Cognitive Kernel. A speech provider can synthesize audio, an image provider can generate images, and a video provider can generate video; their resulting bytes/URLs should be stored as content-addressed artifacts with provenance and evidence.

## APIs

- `GET /api/v1/multimodal/capabilities`
- `POST /api/v1/life/{life_id}/output`
- `GET /api/v1/life/{life_id}/output`

This creates a common output plane for future LAAP voice, vision, avatar, video, spatial UI, and embodied-device interfaces.
