from __future__ import annotations
from .models import ScholarProfile, Manuscript, Formula, ManuscriptStatus
from .formula import FormulaRenderer
from .impact import ImpactAnalyzer
from .publication import PublicationPipeline

class ScholarResearchSystem:
    """Research scholar + agent interface over MUG evidence, memory and publication layers."""
    def __init__(self):
        self.scholars={}; self.manuscripts={}; self.formulas={}
        self.formulas_renderer=FormulaRenderer(); self.impact=ImpactAnalyzer(); self.publication=PublicationPipeline()

    def register_scholar(self,p:ScholarProfile): self.scholars[p.scholar_id]=p; return p
    def create_manuscript(self,m:Manuscript):
        if not m.title.strip() or not m.abstract.strip(): raise ValueError("title and abstract are required")
        self.manuscripts[m.manuscript_id]=m; return m
    def attach_formula(self,manuscript_id:str,f:Formula):
        if manuscript_id not in self.manuscripts: raise KeyError(manuscript_id)
        f=self.formulas_renderer.normalize(f); self.formulas[f.formula_id]=f
        m=self.manuscripts[manuscript_id]
        updated=Manuscript(m.manuscript_id,m.title,m.abstract,m.sections,m.evidence_ids,m.formulas+(f,),m.status,m.authors,m.keywords)
        self.manuscripts[manuscript_id]=updated; return self.formulas_renderer.display(f)
    def advance(self,manuscript_id,target:ManuscriptStatus):
        m=self.manuscripts[manuscript_id]; updated=self.publication.advance(m,target); self.manuscripts[manuscript_id]=updated; return updated
