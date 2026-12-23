# V3.3 integration manifest

This branch is intentionally stacked on V3.2. The proof-mining implementation is introduced in the V3.2 federation branch so the AI-math ingestion and mining substrate land atomically.

Components:
- laap_math/proof_mining/models.py
- parser.py
- strategy_miner.py
- technique_miner.py
- dependency_graph.py
- similarity.py
- mining_service.py
- discovery_bridge.py
- mug_bridge.py
- storage/proof_mining_v33.sql

Data flow:
AI Math Federation -> ProofArtifact -> ProofMiningService -> ProofPattern -> CrossProofAnalogyEngine -> DiscoverySignal -> FrontierEngine.

No mined pattern is authoritative mathematical evidence.
