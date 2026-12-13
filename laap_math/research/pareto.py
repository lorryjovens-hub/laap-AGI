from .models import ParetoPoint
def pareto_frontier(points,maximize):
    out=[]
    for i,p in enumerate(points):
        dominated=False
        for j,q in enumerate(points):
            if i==j: continue
            keys=maximize.keys()
            no_worse=all(q.metrics[k]>=p.metrics[k] if maximize[k] else q.metrics[k]<=p.metrics[k] for k in keys)
            strictly=any(q.metrics[k]>p.metrics[k] if maximize[k] else q.metrics[k]<p.metrics[k] for k in keys)
            if no_worse and strictly: dominated=True; break
        out.append(ParetoPoint(p.candidate_id,p.metrics,dominated))
    return [p for p in out if not p.dominated]
