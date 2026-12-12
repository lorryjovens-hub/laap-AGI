# LAAP Digital Life OS

**One Brain. Many Bodies. One persistent digital life.**

The V0.2 stage turns the V0.1 vertical slice into a real architectural control plane while keeping external infrastructure behind explicit adapters.

## V0.2 implemented

- Identity Authority — persistent life identity plus short-lived, body-scoped delegated capabilities.
- Capability Graph — route goals to capabilities, then select an available body provider.
- Action IR / Action Engine — propose -> route -> authorize -> execute -> verify pipeline.
- Neural Fabric reference — ordered, target-addressed semantic messages with an offline queue.
- World Store — event-sourced semantic state with observation/belief separation, idempotency and replay.
- Memory Fabric — M0 working, M1 episodic, M2 semantic, M3 neural and M4 parametric interfaces; reference consolidation M1 -> M2.
- EwokOS / KUDA adapters — explicit process/IPC/capability and compute boundaries; no kernel implementation is coupled into Cognitive OS.

## Architecture

    NEXUS / Cognitive Runtime
                 |
       +---------+---------+
       |         |         |
    identity  capability  action
       |         |         |
       +---- Neural Fabric ----+
                 |
          +------+------+
          |             |
        world         memory
          |             |
          +------+------+
                 |
           Body Registry
            /         \
         PC Body   Android Body
            \         /
             \       /
             EwokOS / KUDA

## Action contract

Goal -> Plan -> ActionIR -> Policy -> Delegated Capability -> Capability Router
-> Body -> Execution -> Verification -> World Update -> Memory Commit

## Run

    python -m laap.life_os.service --port 8787

The reference service remains dependency-light. Production deployment will replace the in-memory fabric/store with durable event infrastructure, authenticated transport, persistent memory/vector stores, and a real device registry.

## Design rule

> Kernel knows resources. Cognitive OS knows meaning. NEXUS supplies intelligence. Bodies provide embodiment. Neural Fabric connects them.
