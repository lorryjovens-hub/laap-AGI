# LAAP V7.3c — Neural Relay reference transport

## Delivered
Actual aiohttp HTTP request/response transport for signed challenge, session,
continuity pull and heartbeat; strict bounded request/response sizes, global
rate/concurrency limits, explicit loopback-only plaintext test mode; local
online inventory, heartbeat watchdog and session replacement/revocation
fencing. BodyClient uses a host-owned HTTP session and pinned Replica.
It serializes requests, shares the authenticated counter between heartbeat
and pull, refuses redirects, and invalidates the session on failure. No hidden
retry after an ambiguous response; reconnect explicitly.

A trusted local host may authorize one exact local effect on a registered
Runtime adapter, with fresh resource version, online body session and control
epoch. This is a short, single-use local gate, not a transferable actuator
lease. The adapter must implement its own effect-boundary CAS. The existing
Runtime still owns grants, journal, verification and unknown-effect handling.
The network exposes no execute, enroll, grant, resume or revoke endpoint.
The host must exclusively own the relevant Runtime bodies. Never use this
prototype for physical actuators or safety-critical operations.

## Deployment boundaries
Use TLS with certificate verification and protected device/root keys. App
requires request.secure unless explicitly configured for loopback HTTP.
Do not expose loopback test mode via reverse proxy. No proxy headers trusted.
This is a library, not a public deployment or service installer. The host
supplies aiohttp AppRunner/TCPSite with SSLContext, trusted DBs, enrollment
and local operator UI. Relay watchdog runs only while app runs.
Global token bucket is not production DDoS protection; public challenge
endpoints can still be abused to disrupt availability. No cross-host consensus,
hardware driver, remote action transport or offline emergency-stop guarantee.
Heartbeat is authenticated liveness, not evidence of physical safety.
Metadata is historical and not live authority; no automatic memory/plan restore.
Tests exercise real HTTP loopback with two independent databases and Ed25519,
session replacement, revocation, expiry, version conflict and exact local action.

Additional hardening: live challenges cannot be overwritten by unauthenticated fetches; late heartbeats cannot revive prior local control leases; watchdog failure closes admission. Tests include in-flight revocation and an actual TLS socket with certificate verification, rejection of an untrusted certificate and default plaintext denial. The TLS certificate in the test is ephemeral, not a deployment credential.
