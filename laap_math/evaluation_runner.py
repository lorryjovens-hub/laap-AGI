from __future__ import annotations
from dataclasses import dataclass
from statistics import mean

@dataclass(frozen=True)
class EvaluationSummary:
    suite_id:str; cases:int; passed:int; pass_rate:float; recall_at_k:float; regression_ok:bool

class EvaluationRunner:
    def __init__(self,case_runner): self.case_runner=case_runner
    def run(self,suite_id,cases,baseline_pass_rate=0.0,tolerance=0.0):
        rows=list(cases)
        if not rows: return EvaluationSummary(suite_id,0,0,0.0,0.0,True)
        passed=0; recalls=[]
        for case in rows:
            ok,expected,retrieved=self.case_runner(case); passed+=int(ok)
            recalls.append(1.0 if not expected else len(expected&retrieved)/len(expected))
        rate=passed/len(rows)
        return EvaluationSummary(suite_id,len(rows),passed,rate,mean(recalls),rate+tolerance>=baseline_pass_rate)
