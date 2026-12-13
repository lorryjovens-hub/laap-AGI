from .algorithm_synthesizer import AlgorithmSynthesizer
from .capability import capability_delta
from .capability_memory import CapabilityMemory
from .mechanism_miner import MechanismMiner
from .models import AlgorithmHypothesis,BenchmarkResult,BenchmarkSpec,Mechanism,TechnologyCycle,TechnologyStage
class TechnologyLab:
 def __init__(self):
  self.miner=MechanismMiner(); self.synthesizer=AlgorithmSynthesizer(); self.memory=CapabilityMemory()
  self.mechanisms={}; self.hypotheses={}; self.benchmarks={}; self.results={}; self.cycles={}
 def mechanism_from_insight(self,insight):
  m=self.miner.extract(insight); self.mechanisms[m.mechanism_id]=m; return m
 def propose_algorithm(self,mechanism_id,target_system,baseline,metric,expected_delta,risk):
  h=self.synthesizer.synthesize(self.mechanisms[mechanism_id],target_system,baseline,metric,expected_delta,risk); self.hypotheses[h.hypothesis_id]=h; return h
 def define_benchmark(self,hypothesis_id,baseline_config,candidate_config,metric,seeds=(0,1,2),budget=None):
  h=self.hypotheses[hypothesis_id]
  if metric!=h.primary_metric: raise ValueError("benchmark metric must match hypothesis primary metric")
  s=BenchmarkSpec(f"benchmark:{hypothesis_id}",hypothesis_id,baseline_config,candidate_config,metric,tuple(seeds),budget or {}); self.benchmarks[s.benchmark_id]=s; return s
 def record_result(self,result):
  spec=self.benchmarks[result.benchmark_id]
  if result.metric!=spec.metric: raise ValueError("benchmark result metric mismatch")
  if not result.evidence_refs: raise ValueError("benchmark result requires evidence references")
  h=self.hypotheses[spec.hypothesis_id]; d=capability_delta(result)
  c=TechnologyCycle(f"tech:{len(self.cycles)+1}",self.mechanisms[h.mechanism_id].insight_id,h.mechanism_id,h.hypothesis_id,spec.benchmark_id,TechnologyStage.BENCHMARK,d,{"status":"measured","risk":h.risk})
  self.results[result.benchmark_id]=result; self.cycles[c.cycle_id]=c; self.memory.apply_delta(h.target_system,d); return c
