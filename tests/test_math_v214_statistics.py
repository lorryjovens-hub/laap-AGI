from laap_math.technology.statistics import StatisticalVerifier

def test_paired_benchmark_can_be_accepted():
    r=StatisticalVerifier().verify((0.70,0.71,0.69,0.70),(0.82,0.81,0.83,0.82))
    assert r.significant
    assert r.stable
    assert StatisticalVerifier().accepted(r)

def test_non_finite_scores_are_rejected():
    r=StatisticalVerifier().verify((0.7,float("nan"),0.7),(0.8,0.9,0.8))
    assert "non-finite benchmark score" in r.reasons

def test_small_sample_is_not_accepted():
    r=StatisticalVerifier().verify((0.7,),(0.8,))
    assert not StatisticalVerifier().accepted(r)
