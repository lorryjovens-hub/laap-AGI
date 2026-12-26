from __future__ import annotations
import re
from collections import Counter
from .models import ProofPattern
class ProofSimilarityEngine:
    STOP=set("the and of to in for with a an is are was were that this from by on as it be".split())
    def _tokens(self,text):
        return {x for x in re.findall(r"[a-zA-Z_][a-zA-Z0-9_-]{2,}",text.lower()) if x not in self.STOP}
    def text_similarity(self,a,b):
        x,y=self._tokens(a),self._tokens(b)
        return len(x&y)/max(1,len(x|y))
    def pattern_similarity(self,a:ProofPattern,b:ProofPattern):
        sa,sb=set(a.strategies),set(b.strategies); ta,tb=set(a.techniques),set(b.techniques)
        return .55*len(sa&sb)/max(1,len(sa|sb))+.45*len(ta&tb)/max(1,len(ta|tb))
    def nearest(self,pattern,corpus,limit=10):
        return tuple(sorted(((self.pattern_similarity(pattern,x),x) for x in corpus if x.pattern_id!=pattern.pattern_id),key=lambda z:(-z[0],z[1].pattern_id))[:limit])
