from __future__ import annotations
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

class ScholarRole(StrEnum):
    PRINCIPAL_INVESTIGATOR="principal_investigator"
    RESEARCHER="researcher"
    REVIEWER="reviewer"
    RESEARCH_AGENT="research_agent"

class ManuscriptStatus(StrEnum):
    DRAFT="draft"; EVIDENCE_READY="evidence_ready"; INTERNAL_REVIEW="internal_review"
    SUBMISSION_READY="submission_ready"; SUBMITTED="submitted"; PUBLISHED="published"

@dataclass(frozen=True)
class ScholarProfile:
    scholar_id:str; name:str; affiliation:str=""; fields:tuple[str,...]=()
    roles:tuple[ScholarRole,...]=(ScholarRole.RESEARCHER,); agent_id:str|None=None

@dataclass(frozen=True)
class Formula:
    formula_id:str; latex:str; label:str=""; description:str=""; variables:dict[str,str]=field(default_factory=dict)

@dataclass(frozen=True)
class Manuscript:
    manuscript_id:str; title:str; abstract:str; sections:dict[str,str]
    evidence_ids:tuple[str,...]=(); formulas:tuple[Formula,...]=()
    status:ManuscriptStatus=ManuscriptStatus.DRAFT
    authors:tuple[str,...]=(); keywords:tuple[str,...]=()

@dataclass(frozen=True)
class ImpactAssessment:
    discovery_id:str; novelty:float; rigor:float; reproducibility:float
    theoretical_impact:float; algorithmic_impact:float; scientific_impact:float
    risks:tuple[str,...]; affected_fields:tuple[str,...]; rationale:str

@dataclass(frozen=True)
class ResearchDirection:
    direction_id:str; title:str; rationale:str; priority:float
    prerequisites:tuple[str,...]; falsifier:str; expected_impact:str
