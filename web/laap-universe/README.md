# LAAP Mathematical Universe Web

Spatial frontend for the LAAP Mathematical Research OS.

## Visual system

- Dark spatial scientific aesthetic
- Apple-inspired liquid glass and tactile depth
- Three.js / React Three Fiber mathematical universe
- Evidence-first research UX
- Desktop-first responsive layout
- Reduced-motion accessibility

## Core surfaces

- Mathematical Universe
- AI Research Lab
- Discovery Frontier
- Verification Firewall
- Global Research Arena
- Live Research activity

## Architecture

The frontend is deliberately separated from persistence. It should consume the existing LAAP Research OS through REST, SSE/WebSocket and MCP adapters.

Planned routes include Universe, Search, Theorems, Proofs, Discovery, Frontier, Research, Experiments, Failures, Mathlib, Agents, Arena and Memory.

## Run

```bash
cd web/laap-universe
npm install
npm run dev
```

This first slice establishes the visual foundation and 3D universe renderer. Backend integration is the next layer.