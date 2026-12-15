import math
from .models import StatisticalEvaluation
class StatisticalEvaluator:
    def evaluate(self,metric,baseline,candidate,reproducible=True):
        if len(baseline)!=len(candidate) or not baseline: raise ValueError("baseline and candidate must have equal non-zero samples")
        if any(not math.isfinite(x) for x in (*baseline,*candidate)): raise ValueError("metrics must be finite")
        bm=sum(baseline)/len(baseline); cm=sum(candidate)/len(candidate); delta=cm-bm
        rel=delta/abs(bm) if bm else (0.0 if delta==0 else math.copysign(float("inf"),delta))
        diffs=[c-b for b,c in zip(baseline,candidate)]; dm=sum(diffs)/len(diffs)
        variance=sum((x-dm)**2 for x in diffs)/max(1,len(diffs)-1); sd=math.sqrt(variance)
        effect=dm/sd if sd else (0.0 if dm==0 else math.copysign(float("inf"),dm))
        directional=all(c>=b for b,c in zip(baseline,candidate)) or all(c<=b for b,c in zip(baseline,candidate))
        confidence=min(1.0,0.5+0.1*len(diffs)+min(0.4,abs(effect)/10))
        significant=len(diffs)>=3 and directional and abs(effect)>=0.5
        return StatisticalEvaluation(metric,bm,cm,delta,rel,len(diffs),variance,effect,confidence,bool(reproducible),significant)
