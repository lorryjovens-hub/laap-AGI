"""V2.3 reproducible mathematical research evaluation.

The harness evaluates capabilities, not truth claims. Dataset/corpus revisions
must be recorded by callers so results remain reproducible.
"""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum
from hashlib import sha256
import json
from statistics import mean
from typing import Any, Callable, Iterable, Mapping

class BenchmarkKind(str,Enum):
    THEOREM_RETRIEVAL="theorem_retrieval"
    COUNTEREXAMPLE="counterexample"
    PROOF_SEARCH="proof_search"
    FORMALIZATION="formalization"
    CONJECTURE_GENERATION="conjecture_generation"
    DISCOVERY_RANKING="discovery_ranking"
    FAILURE_RECOVERY="failure_recovery"

@dataclass(frozen=True)
class BenchmarkCase:
    case_id:str; kind:BenchmarkKind; prompt:str
    expected:tuple[str,...]=(); metadata:Mapping[str,Any]=None

@dataclass(frozen=True)
class EvaluationResult:
    suite_id:str; corpus_revision:str; cases:int; passed:int
    pass_rate:float; recall_at_k:float; mean_score:float
    regression_ok:bool; result_digest:str

class ResearchBenchmark:
    def __init__(self, runner:Callable[[BenchmarkCase],Mapping[str,Any]]): self.runner=runner
    @staticmethod
    def _recall(expected,retrieved):
        if not expected:return 1.0
        return len(set(expected)&set(retrieved))/len(set(expected))
    def run(self,suite_id:str,corpus_revision:str,cases:Iterable[BenchmarkCase],
            baseline:float=0.0,tolerance:float=0.0)->EvaluationResult:
        rows=list(cases)
        if not suite_id.strip() or not corpus_revision.strip(): raise ValueError("suite_id and corpus_revision are required")
        if not rows: return EvaluationResult(suite_id,corpus_revision,0,0,0.0,0.0,0.0,True,self._digest(suite_id,corpus_revision,[]))
        records=[]; passed=0; recalls=[]; scores=[]
        for case in rows:
            out=dict(self.runner(case))
            ok=bool(out.get("passed",False)); retrieved=tuple(out.get("retrieved",()))
            score=max(0.0,min(1.0,float(out.get("score",1.0 if ok else 0.0))))
            passed+=int(ok); recalls.append(self._recall(case.expected,retrieved)); scores.append(score)
            records.append({"case_id":case.case_id,"passed":ok,"score":score,"retrieved":sorted(map(str,retrieved))})
        rate=passed/len(rows)
        digest=self._digest(suite_id,corpus_revision,records)
        return EvaluationResult(suite_id,corpus_revision,len(rows),passed,rate,mean(recalls),mean(scores),rate+tolerance>=baseline,digest)
    @staticmethod
    def _digest(suite,revision,records):
        raw=json.dumps({"suite":suite,"revision":revision,"records":records},sort_keys=True,separators=(",",":")).encode()
        return sha256(raw).hexdigest()
