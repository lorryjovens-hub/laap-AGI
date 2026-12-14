from __future__ import annotations
from dataclasses import dataclass
from math import isfinite, sqrt
from statistics import mean, stdev

@dataclass(frozen=True)
class StatisticalVerification:
    sample_count:int; baseline_mean:float; candidate_mean:float; absolute_delta:float; relative_delta:float
    paired_mean_delta:float; paired_stddev:float; standard_error:float; ci95_low:float; ci95_high:float
    effect_size:float; stable:bool; significant:bool; reasons:tuple[str,...]

class StatisticalVerifier:
    """Deterministic paired-sample checks for benchmark evidence."""
    def verify(self, baseline:tuple[float,...], candidate:tuple[float,...], min_samples:int=3)->StatisticalVerification:
        reasons=[]
        if len(baseline)!=len(candidate): reasons.append("baseline/candidate sample counts differ")
        n=min(len(baseline),len(candidate))
        if n<min_samples: reasons.append(f"insufficient samples: {n} < {min_samples}")
        if not all(isfinite(x) for x in (*baseline,*candidate)): reasons.append("non-finite benchmark score")
        if reasons and "non-finite benchmark score" in reasons:
            bm=mean(baseline[:n]) if n and all(isfinite(x) for x in baseline[:n]) else 0.0
            cm=mean(candidate[:n]) if n and all(isfinite(x) for x in candidate[:n]) else 0.0
            return StatisticalVerification(n,bm,cm,cm-bm,(cm-bm)/bm if bm else 0.0,0.0,0.0,0.0,0.0,0.0,0.0,False,False,tuple(reasons))
        if n:
            diffs=tuple(candidate[i]-baseline[i] for i in range(n))
            dmean=mean(diffs); sd=stdev(diffs) if n>1 else 0.0; se=sd/sqrt(n)
            margin=1.96*se; ci_low,ci_high=dmean-margin,dmean+margin
            bm,cm=mean(baseline[:n]),mean(candidate[:n])
            effect=dmean/sd if sd>0 else (float("inf") if dmean>0 else 0.0)
            stable=(sd==0 or abs(sd)<=max(abs(dmean),1e-12)*2)
            significant=(ci_low>0 or ci_high<0) and n>=min_samples
        else: bm=cm=dmean=sd=se=ci_low=ci_high=effect=0.0; stable=significant=False
        return StatisticalVerification(n,bm,cm,cm-bm,(cm-bm)/bm if bm else 0.0,dmean,sd,se,ci_low,ci_high,effect,stable,significant,tuple(reasons))
    def accepted(self,result:StatisticalVerification)->bool:
        return not result.reasons and result.significant and result.stable
