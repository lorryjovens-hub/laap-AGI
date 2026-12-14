from laap_math.integration import LAAPScienceBridge, ResearchSignal

class T:
    def __init__(self): self.calls=[]
    def send(self,path,payload): self.calls.append((path,payload)); return {"ok":True}

def test_life_bridge_routes_research_signal_and_goal():
    t=T(); b=LAAPScienceBridge(t)
    b.register_life("aris")
    b.push_signal(ResearchSignal("s1","aris","lean",{"theorem":"T"},.9,.99))
    b.set_goal("aris","prove T")
    b.request_cycle("aris")
    assert [x[0] for x in t.calls]==["/api/v1/life","/api/v1/life/aris/signals","/api/v1/life/aris/goal","/api/v1/life/aris/step"]
