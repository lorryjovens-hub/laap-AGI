from __future__ import annotations
import re
from collections import Counter
from .models import ProofNode,ProofStrategy

class ProofStrategyMiner:
    RULES={
        ProofStrategy.CONTRADICTION:(r"contradiction",r"assume.*false",r"impossible"),
        ProofStrategy.INDUCTION:(r"induction",r"induct"),
        ProofStrategy.REDUCTION:(r"reduce",r"reduction",r"equivalent to"),
        ProofStrategy.EXTREMAL:(r"minimal counterexample",r"extremal",r"maximal"),
        ProofStrategy.PROBABILISTIC:(r"probabil",r"random variable",r"expectation"),
        ProofStrategy.ALGEBRAIC:(r"algebraic",r"polynomial",r"factoriz",r"ring"),
        ProofStrategy.ANALYTIC:(r"estimate",r"inequality",r"integral",r"analytic",r"bound"),
        ProofStrategy.SPECTRAL:(r"spectral",r"eigenvalue",r"operator"),
        ProofStrategy.COMPACTNESS:(r"compact",r"subsequence",r"convergence"),
        ProofStrategy.DESCENT:(r"descent",r"smaller solution",r"height"),
        ProofStrategy.GEOMETRIC:(r"geometric",r"manifold",r"topolog"),
        ProofStrategy.COMPUTATIONAL:(r"computer",r"machine.?check",r"verified by computation",r"lean"),
        ProofStrategy.CONSTRUCTION:(r"construct",r"define.*sequence",r"explicitly"),
    }
    def mine(self,nodes):
        scores=Counter()
        for n in nodes:
            t=n.text.lower()
            for strategy,patterns in self.RULES.items():
                scores[strategy]+=sum(bool(re.search(p,t)) for p in patterns)
        if not scores:return ((ProofStrategy.UNKNOWN,0.0),)
        total=sum(scores.values()) or 1
        out=[(s,min(1.,v/total)) for s,v in scores.items()]
        if len(out)>2 and sum(v>.08 for _,v in out)>=3: out.append((ProofStrategy.HYBRID,min(1.,sum(v for _,v in out))))
        return tuple(sorted(out,key=lambda x:(-x[1],x[0].value)))
