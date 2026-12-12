# LAAP Digital Life OS

One Brain. Many Bodies. One persistent digital life.

This repository is evolving from the original LAAP/AGI experiments toward a production-oriented Digital Life OS. The current implementation is a dependency-light reference slice designed to make the architecture executable before introducing heavyweight infrastructure.

## Current vertical slice
LifeProcess -> BodyRegistry -> PolicyEngine -> WorldStore -> MemoryFabric -> Event Trace -> HTTP control surface

## Run
python -m laap.life_os.service --port 8787

Health: GET /health
World: GET /v1/world
Bodies: GET /v1/bodies

Start life with POST /v1/life/start. Register a body with POST /v1/bodies/register.

## Design rule
Kernel knows resources. Cognitive OS knows meaning. NEXUS supplies intelligence. Bodies provide embodiment. Neural Fabric connects them.
