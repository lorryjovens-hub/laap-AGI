from __future__ import annotations
from dataclasses import dataclass,field
from enum import Enum
from typing import Any
import time,uuid
from .domains import Domain
class ExplorationStatus(str,Enum): PROPOSED="proposed"; PLANNED="planned"; RUNNING="running"; EVIDENCE_READY="evidence_ready"; COMPLETED="completed"; REJECTED="rejected"
class ResearchMethod(str,Enum): LITERATURE="literature"; FORMAL_PROOF="formal_proof"; SIMULATION="simulation"; EXPERIMENT="experiment"; BENCHMARK="benchmark"; OBSERVATION="observation"; DATA_ANALYSIS="data_analysis"; CROSS_DOMAIN="cross_domain"
@dataclass
class ResearchQuestion:
    question_id:str
    title:str
    statement:str
    domains:tuple[Domain,...]
    methods:tuple[ResearchMethod,...]
    priority:float=0.5
    status:ExplorationStatus=ExplorationStatus.PROPOSED
    parent_id:str|None=None
    metadata:dict[str,Any]=field(default_factory=dict)
@dataclass
class ExplorationPlan:
    plan_id:str
    question_id:str
    stages:tuple[str,...]
    domain_roles:dict[str,str]
    required_evidence:tuple[str,...]
    risks:tuple[str,...]
    estimated_compute:float
    created_at:float=field(default_factory=time.time)
@dataclass
class ExplorationResult:
    result_id:str
    plan_id:str
    domain:Domain
    claims:tuple[str,...]
    evidence_refs:tuple[str,...]
    confidence:float
    status:ExplorationStatus
    metadata:dict[str,Any]=field(default_factory=dict)
