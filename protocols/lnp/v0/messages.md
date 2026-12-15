# LNP v0 message catalog

LNP is the Brain <-> Body <-> World <-> Memory protocol. MCP remains the tool/context protocol; LNP is the distributed digital-life protocol.

## Core messages
- hello
- heartbeat
- capability.register
- sensor.event
- body.health
- world.patch
- goal.submit
- action.propose
- action.authorize
- action.execute
- action.result
- memory.commit
- sync.request

## Boundary rules
1. Safety-critical reflexes never depend on a remote Brain.
2. Action execution requires a valid life_id, body_id, capability and policy decision.
3. Observations and beliefs are separate data types.
4. Messages are idempotent through message_id/sequence.
5. Offline Bodies buffer events and replay after reconnect.
