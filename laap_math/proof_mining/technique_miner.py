from __future__ import annotations
import re
from .models import ProofNode,ProofTechnique

class ProofTechniqueMiner:
    RULES={
        ProofTechnique.ZERO_FREE_REGION:(r"zero.?free",r"riemann hypothesis",r"dirichlet l"),
        ProofTechnique.EXPLICIT_FORMULA:(r"explicit formula",r"von mangoldt",r"zeros? of.*zeta"),
        ProofTechnique.SIEVE:(r"sieve",r"selberg",r"large sieve"),
        ProofTechnique.MODULARITY:(r"modularity",r"modular form",r"modular"),
        ProofTechnique.AUTOMORPHIC_FORMS:(r"automorphic",r"trace formula"),
        ProofTechnique.REPRESENTATION_THEORY:(r"representation theory",r"representation"),
        ProofTechnique.HARMONIC_ANALYSIS:(r"harmonic analysis",r"fourier",r"restriction theorem",r"kakeya"),
        ProofTechnique.P_ADIC:(r"p-adic",r"p adic",r"adic"),
        ProofTechnique.ALGEBRAIC_GEOMETRY:(r"algebraic geometry",r"scheme",r"cohomology"),
        ProofTechnique.SPECTRAL_THEORY:(r"spectral",r"eigenvalue",r"operator"),
        ProofTechnique.COMPACTNESS:(r"compactness",r"compact"),
        ProofTechnique.CONCENTRATION:(r"concentration inequality",r"concentration"),
        ProofTechnique.REDUCTION:(r"reduction",r"reduce to"),
        ProofTechnique.CASE_ANALYSIS:(r"case analysis",r"cases"),
        ProofTechnique.COMPUTER_CHECK:(r"computer.?check",r"machine.?check",r"verified by computer"),
        ProofTechnique.LEAN_FORMALIZATION:(r"\blean\b",r"mathlib",r"formaliz"),
    }
    def mine(self,nodes):
        out=[]
        text=" ".join(n.text.lower() for n in nodes)
        for technique,patterns in self.RULES.items():
            hits=sum(bool(re.search(p,text)) for p in patterns)
            if hits: out.append((technique,min(1.,hits/len(patterns))))
        return tuple(sorted(out,key=lambda x:(-x[1],x[0].value))) or ((ProofTechnique.UNKNOWN,0.),)
