from laap_math.research_benchmark import BenchmarkCase,BenchmarkKind,ResearchBenchmark

def test_benchmark_is_reproducible():
    cases=[BenchmarkCase("t1",BenchmarkKind.THEOREM_RETRIEVAL,"find T",("T",))]
    b=ResearchBenchmark(lambda c: {"passed":True,"retrieved":["T"],"score":1.0})
    a=b.run("suite","corpus-v1",cases); z=b.run("suite","corpus-v1",cases)
    assert a==z and a.pass_rate==1.0 and a.recall_at_k==1.0 and len(a.result_digest)==64

def test_regression_gate():
    cases=[BenchmarkCase("t1",BenchmarkKind.PROOF_SEARCH,"prove",("p",))]
    b=ResearchBenchmark(lambda c: {"passed":False,"retrieved":[],"score":.2})
    r=b.run("suite","v1",cases,baseline=.9)
    assert not r.regression_ok and r.mean_score==.2

def test_empty_suite():
    b=ResearchBenchmark(lambda c: {})
    r=b.run("empty","v1",[])
    assert r.cases==0 and r.regression_ok
