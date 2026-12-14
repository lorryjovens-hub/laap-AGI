from __future__ import annotations
import html, re
from .models import Formula

class FormulaRenderer:
    """Canonical formula representation for Markdown/LaTeX and safe HTML/MathJax output."""
    _valid = re.compile(r"^[\\$\\\[\\\]\\(\\)\\{\\}\w\s\d.,:+\-*/=<>&|^_()\\\\]+$", re.UNICODE)

    def normalize(self, formula:Formula)->Formula:
        latex=" ".join(formula.latex.strip().split())
        if not latex: raise ValueError("formula latex is required")
        return Formula(formula.formula_id, latex, formula.label, formula.description, formula.variables)

    def display(self, formula:Formula)->dict[str,str]:
        f=self.normalize(formula)
        return {"id":f.formula_id,"latex":f.latex,"display_mathjax":f"\\[{f.latex}\\]","inline_mathjax":f"\\({f.latex}\\)","label":f.label}

    def markdown(self, formula:Formula)->str:
        f=self.normalize(formula)
        label=f"\\tag{{{f.label}}}" if f.label else ""
        return f"\\[{f.latex} {label}\\]"

    def html(self, formula:Formula)->str:
        f=self.normalize(formula)
        return f'<span class="math-formula" data-formula-id="{html.escape(f.formula_id)}">\\({html.escape(f.latex)}\\)</span>'
