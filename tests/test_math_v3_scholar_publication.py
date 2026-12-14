from laap_math.scholar import *
def test_formula_and_publication_gate():
    s=ScholarResearchSystem()
    m=Manuscript("m1","A theorem","An abstract",{"Introduction":"A result."},("ev1",),authors=("s1",))
    s.create_manuscript(m)
    f=s.attach_formula("m1",Formula("eq1",r"\Delta C=C_{candidate}-C_{baseline}","capability"))
    assert "latex" in f and "eq1" in f["id"]
    out=s.advance("m1",ManuscriptStatus.EVIDENCE_READY)
    assert out.status==ManuscriptStatus.EVIDENCE_READY
    tex=s.publication.render_latex(out)
    assert "\\section{Introduction}" in tex
def test_publication_rejects_unbacked_evidence_stage():
    s=ScholarResearchSystem()
    s.create_manuscript(Manuscript("m2","Draft","Abstract",{"Results":"..." }))
    try: s.advance("m2",ManuscriptStatus.SUBMISSION_READY); assert False
    except ValueError: pass
def test_impact_generates_directions():
    a=ImpactAnalyzer().assess("d1",novelty=.9,evidence_strength=.9,reproducibility=.8,theoretical_relevance=.8,algorithmic_relevance=.7)
    assert a.scientific_impact>.7
    assert len(ImpactAnalyzer().directions(a))==4
