from __future__ import annotations
from dataclasses import dataclass,field
from enum import StrEnum
from hashlib import sha256
import json
from typing import Mapping,Any

class ProofStrategy(StrEnum):
    CONTRADICTION="contradiction"; INDUCTION="induction"; REDUCTION="reduction"; EXTREMAL="extremal_argument"; PROBABILISTIC="probabilistic_method"; ALGEBRAIC="algebraic_transformation"; ANALYTIC="analytic_estimate"; SPECTRAL="spectral_argument"; COMPACTNESS="compactness"; DESCENT="descent"; GEOMETRIC="geometric_argument"; COMPUTATIONAL="computational_verification"; CONSTRUCTION="constructive"; HYBRID="hybrid"; UNKNOWN="unknown"

class ProofTechnique(StrEnum):
    ZERO_FREE_REGION="zero_free_region"; EXPLICIT_FORMULA="explicit_formula"; SIEVE="sieve"; MODULARITY="modularity"; AUTOMORPHIC_FORMS="automorphic_forms"; REPRESENTATION_THEORY="representation_theory"; HARMONIC_ANALYSIS="harmonic_analysis"; P_ADIC="p_adic_method"; ALGEBRAIC_GEOMETRY="algebraic_geometry"; SPECTRAL_THEORY="spectral_theory"; COMPACTNESS="compactness"; CONCENTRATION="concentration"; REDUCTION="reduction"; CASE_ANALYSIS="case_analysis"; COMPUTER_CHECK="computer_checked"; LEAN_FORMALIZATION="lean_formalization"; UNKNOWN="unknown"

@dataclass(frozen=True)
class ProofArtifact:
    artifact_id:str; title:str; source_id:str; source_revision:str|None; text:str
    formal_system:str|None=None; formal_url:str|None=None; metadata:Mapping[str,Any]=field(default_factory=dict)

@dataclass(frozen=True)
class ProofClaim:
    claim_id:str; artifact_id:str; statement:str; kind:str="theorem"; order:int=0
    parent_claim_id:str|None=None; confidence:float=0.0

@dataclass(frozen=True)
class ProofNode:
    node_id:str; artifact_id:str; kind:str; text:str; order:int=0; claim_id:str|None=None
    metadata:Mapping[str,Any]=field(default_factory=dict)

@dataclass(frozen=True)
class ProofEdge:
    source:str; target:str; relation:str; weight:float=1.0

@dataclass(frozen=True)
class ProofPattern:
    pattern_id:str; artifact_id:str; strategies:tuple[str,...]; techniques:tuple[str,...]
    node_count:int; edge_count:int; confidence:float; rationale:tuple[str,...]=()
    fingerprint:str=""

def pattern_fingerprint(artifact_id,strategies,techniques)->str:
    p=json.dumps({"artifact_id":artifact_id,"strategies":sorted(str(x) for x in strategies),"techniques":sorted(str(x) for x in techniques)},sort_keys=True,separators=(",",":"))
    return sha256(p.encode()).hexdigest()
