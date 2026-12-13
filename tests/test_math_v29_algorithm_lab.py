from laap_math.technology import AlgorithmSandbox,BenchmarkRunner,BenchmarkSpec,CapabilityMemory,CapabilitySnapshot
def test_sandbox_and_runner():
 s=AlgorithmSandbox(); s.register("baseline",lambda x:{"score":.4}); s.register("candidate",lambda x:{"score":.5})
 r=BenchmarkRunner(s).run(BenchmarkSpec("b1","h1",{},{},"score",(0,1,2),{}),"baseline","candidate","score")
 assert r.aggregate.delta==.1 and len(r.results)==3
def test_capability_memory():
 m=CapabilityMemory(); m.record(CapabilitySnapshot("s1","router",{"score":.4})); assert m.latest("router").metrics["score"]==.4