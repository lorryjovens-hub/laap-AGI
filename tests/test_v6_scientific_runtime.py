from laap.scientific_runtime import Observation,ScientificDiscoveryRuntime,DiscoveryState
def test_scientific_cycle_fuses_observations_and_plans_swarm():
    r=ScientificDiscoveryRuntime()
    c=r.start("life:1",[Observation("o1","audio",1000,"ref:a",.9),Observation("o2","vision",1060,"ref:v",.8)])
    assert c.state==DiscoveryState.QUESTION
    q=r.formulate(c,"Explain the observed anomaly",["mathematics","physics"])
    tasks=r.plan_swarm(c,q)
    assert c.state==DiscoveryState.PLAN
    assert len(tasks)>=4
    assert tasks[0].role.value=="research_director"
