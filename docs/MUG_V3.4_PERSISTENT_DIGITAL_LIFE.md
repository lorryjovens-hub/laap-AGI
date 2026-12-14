# MUG V3.4 — Persistent Digital Research Life Runtime

The research agent now has an explicit persistent-life control loop.

## Runtime loop

Perception → Attention → World Model → Self Model → Homeostasis → Goal Hierarchy → Deliberation → Authorized Intent → Worker → Evidence → Learning → Reflection → Memory → next cycle.

## Self model

The system maintains an explicit engineering representation of:
- identity
- capabilities
- limitations
- permissions
- current intent
- uncertainty

## Attention

Signals are ranked by salience, confidence, goal relevance, risk and uncertainty. This provides a bounded attention budget rather than treating every incoming event equally.

## Goal hierarchy

Goals are represented as a tree with level, parent, priority and status. Long-horizon research programs can therefore decompose into problems, hypotheses and actions.

## Reflection

Each cycle produces structured reflection questions:
- what changed?
- which assumptions remain uncertain?
- what evidence is missing?
- what should be investigated next?

Reflection is stored as durable research state.

## Persistence

V2.19 adds:
- mug_life_goals
- mug_life_self_models
- mug_life_reflections

The runtime is designed so a future process restart can reconstruct the digital life rather than losing its state.

## Safety boundary

The lifecycle runtime produces bounded action intents. It does not grant unrestricted external agency. Production mutation, network access, financial actions and other side effects remain behind explicit authorization, worker and evidence gates.

## LAAP integration

LAAP is the organism-level substrate. MUG is its scientific cognition system. The persistent life runtime is the bridge between continuous agency and rigorous mathematical research.
