from __future__ import annotations
import hashlib,json
from .models import Manuscript, ManuscriptStatus

class PublicationPipeline:
    ORDER=(ManuscriptStatus.DRAFT,ManuscriptStatus.EVIDENCE_READY,ManuscriptStatus.INTERNAL_REVIEW,ManuscriptStatus.SUBMISSION_READY,ManuscriptStatus.SUBMITTED,ManuscriptStatus.PUBLISHED)
    def advance(self,m:Manuscript, target:ManuscriptStatus)->Manuscript:
        if self.ORDER.index(target) < self.ORDER.index(m.status):
            raise ValueError("publication status cannot move backwards")
        if target in (ManuscriptStatus.EVIDENCE_READY,ManuscriptStatus.SUBMISSION_READY) and not m.evidence_ids:
            raise ValueError("publication stage requires linked evidence")
        return Manuscript(m.manuscript_id,m.title,m.abstract,m.sections,m.evidence_ids,m.formulas,target,m.authors,m.keywords)

    def render_latex(self,m:Manuscript)->str:
        parts=[f"\\title{{{m.title}}}",f"\\begin{{abstract}}{m.abstract}\\end{{abstract}}"]
        for name,body in m.sections.items(): parts.append(f"\\section{{{name}}}\n{body}")
        for f in m.formulas: parts.append(f"\\begin{{equation}}{f.latex}\\label{{eq:{f.formula_id}}}\\end{{equation}}")
        return "\n".join(parts)

    def package_digest(self,m:Manuscript)->str:
        payload={"manuscript":m.__dict__,"status":m.status.value}
        return hashlib.sha256(json.dumps(payload,sort_keys=True,default=str).encode()).hexdigest()
