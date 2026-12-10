from dataclasses import dataclass

@dataclass(frozen=True)
class FrontierItem:
    object_id:str; openness:float; activity:float; formal_gap:float; uncertainty:float; score:float

class FrontierRanker:
    def rank(self,items):
        out=[]
        for x in items:
            score=0.35*x.openness+0.25*x.activity+0.25*x.formal_gap+0.15*x.uncertainty
            out.append(FrontierItem(x.object_id,x.openness,x.activity,x.formal_gap,x.uncertainty,score))
        return tuple(sorted(out,key=lambda x:(-x.score,x.object_id)))
