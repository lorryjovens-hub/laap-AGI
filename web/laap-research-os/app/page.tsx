"use client";
import {useEffect,useMemo,useState} from "react";
type Dashboard={entities:{total:number;by_type:Record<string,number>;by_status:Record<string,number>};edges:number;memory_items:number};
type Hit={entity_id:string;name:string;entity_type:string;status:string;score:number;reason:string};
type AppCandidate={application_id:string;target_system:string;algorithmic_change:string;measurable_metric:string;stage:string;expected_gain:number};
type ResearchState={version:string;engine:string;database:{total:number;accepted:number;rejected:number};gates:{network:boolean;production_mutation:boolean;evidence_required:boolean}};
type RuntimeState={version:string;status:string;components:Record<string,string>;invariants:Record<string,boolean>};
const fallback:Dashboard={entities:{total:1248,by_type:{THEOREM:382,OBJECT:214,STRUCTURE:176,PROBLEM:91},by_status:{VERIFIED:612,OPEN:304,PROPOSED:227,DISPROVED:105}},edges:3842,memory_items:486};
const modules=[["UNIVERSE","Mathematical Universe","Explore canonical objects, structures and relations."],["FRONTIER","Research Frontier","Track open problems, conjectures and research gaps."],["RESEARCH","Research Lab","Observe active research trajectories and evidence."],["PROOF","Lean Proof Studio","Inspect formal declarations and verification state."],["MEMORY","Research Memory","Replay hypotheses, failures, insights and proof attempts."]];
const stages=["discovery","mechanism","algorithm","benchmark","prototype","deployment"];
export default function Home(){
 const [data,setData]=useState<Dashboard>(fallback); const [q,setQ]=useState(""); const [hits,setHits]=useState<Hit[]>([]); const [selected,setSelected]=useState<Hit|null>(null); const [apps,setApps]=useState<AppCandidate[]>([]); const [research,setResearch]=useState<ResearchState|null>(null); const [runs,setRuns]=useState<any[]>([]); const [runtime,setRuntime]=useState<RuntimeState|null>(null);
 useEffect(()=>{fetch("/api/v1/dashboard").then(r=>r.ok?r.json():null).then(x=>x&&setData(x)).catch(()=>{});fetch("/api/v1/applications").then(r=>r.ok?r.json():null).then(x=>x&&setApps(x.applications||[])).catch(()=>{}); fetch("/api/v1/research/autonomous/status").then(r=>r.ok?r.json():null).then(x=>x&&setResearch(x)).catch(()=>{}); fetch("/api/v1/runtime/status").then(r=>r.ok?r.json():null).then(x=>x&&setRuntime(x)).catch(()=>{}); fetch("/api/v1/research/autonomous/runs?limit=8").then(r=>r.ok?r.json():null).then(x=>x&&setRuns(x.runs||[])).catch(()=>{});},[]);
 async function search(e:React.FormEvent){e.preventDefault();if(!q.trim())return;const r=await fetch("/api/v1/search?q="+encodeURIComponent(q)+"&limit=8");if(r.ok)setHits((await r.json()).hits||[]);}
 const bars=useMemo(()=>Object.entries(data.entities.by_type).slice(0,6),[data]);
 return <main className="shell">
  <header className="topbar"><div><strong>LAAP</strong><span>Mathematical Research OS · V2.12</span></div><div className="status"><i/> RSI research loop ready</div></header>
  <section className="hero"><p className="eyebrow">RESEARCH OPERATING SYSTEM</p><h1>From mathematical discovery<br/>to technological capability.</h1><p className="lead">A unified system for discovery, formal verification, research trajectories, mathematical memory and the translation of proofs into falsifiable engineering experiments.</p>
   <form className="search" onSubmit={search}><span>⌕</span><input value={q} onChange={e=>setQ(e.target.value)} placeholder="Search the mathematical universe…" aria-label="Search mathematics"/><button>Search</button></form>
   {hits.length>0&&<div className="results">{hits.map(h=><button key={h.entity_id} onClick={()=>setSelected(h)}><b>{h.name}</b><span>{h.entity_type} · {h.status} · {h.score.toFixed(2)}</span></button>)}</div>}
  </section>
  <section className="metrics"><Metric label="Canonical entities" value={data.entities.total}/><Metric label="Graph relations" value={data.edges}/><Metric label="Research memory" value={data.memory_items}/><Metric label="Verified" value={data.entities.by_status?.VERIFIED||0}/></section>
  <section className="grid">{modules.map(([label,title,desc])=><article key={label} className="card"><div className="tag">{label}</div><h2>{title}</h2><p>{desc}</p><button onClick={()=>setQ(title.replace("Mathematical ",""))}>Explore →</button></article>)}</section>
  <section className="panel translation"><div className="sectionHead"><div><p className="eyebrow">MATH → TECHNOLOGY</p><h2>Application Translation Engine</h2><p>A proof is not a product. We extract a mechanism, define an algorithmic hypothesis, benchmark it, then gate prototype and deployment with evidence.</p></div><span className="pill">{apps.length} candidates</span></div>
   <div className="pipeline">{stages.map((s,i)=><div key={s} className="stage"><b>{String(i+1).padStart(2,"0")}</b><span>{s}</span>{i<stages.length-1&&<i>→</i>}</div>)}</div>
   <div className="applicationGrid">{apps.map(a=><article className="appCard" key={a.application_id}><div className="tag">{a.stage.toUpperCase()}</div><h3>{a.target_system}</h3><p>{a.algorithmic_change}</p><small>Metric: {a.measurable_metric} · Expected delta: +{Math.round(a.expected_gain*100)}%</small></article>)}</div>
  </section>
  <section className="panel">
   <div className="sectionHead"><div><p className="eyebrow">V2.12 UNIFIED RUNTIME</p><h2>Research Infrastructure Health</h2><p>One control plane connects mathematical research, technology translation, experiments, evidence, memory and RSI.</p></div><span className="pill">{runtime?.status||"loading"}</span></div>
   <div className="metrics"><Metric label="Runtime" value={runtime?.version||"—"}/><Metric label="Components" value={Object.keys(runtime?.components||{}).length}/><Metric label="Audit log" value={runtime?.invariants.audit_log_enabled?"ON":"OFF"}/><Metric label="Production mutation" value={runtime?.invariants.production_mutation_disabled?"BLOCKED":"CHECK"}/></div>
   <div className="applicationGrid">{Object.entries(runtime?.components||{}).map(([k,v])=><article className="appCard" key={k}><div className="tag">{String(v).toUpperCase()}</div><h3>{k}</h3><p>Unified runtime component</p></article>)}</div>
  </section>
  <section className="panel">
   <div className="sectionHead"><div><p className="eyebrow">V2.10 AUTONOMOUS RESEARCH</p><h2>Experiment Control Plane</h2><p>Frontend → API → SQLite → isolated research workers → evidence → capability delta → RSI.</p></div><span className="pill">{research?.engine||"loading"}</span></div>
   <div className="metrics"><Metric label="Persisted runs" value={research?.database.total||0}/><Metric label="Accepted" value={research?.database.accepted||0}/><Metric label="Rejected" value={research?.database.rejected||0}/><Metric label="Network" value={research?.gates.network?1:0}/></div>
   <div className="applicationGrid">{runs.length?runs.map((r)=><article className="appCard" key={r.run_id}><div className="tag">{r.status.toUpperCase()}</div><h3>{r.run_id}</h3><p>{r.problem_id} · {r.plan_id}</p><small>Evidence: {r.evidence_id||"pending"} · Delta: {JSON.stringify(JSON.parse(r.capability_delta_json||"{}"))}</small></article>):<article className="appCard"><div className="tag">READY</div><h3>No experiments persisted yet</h3><p>Create a plan from the API or research agent; the same state will appear here.</p></article>}</div>
  </section>
  <section className="panel">
   <div className="sectionHead"><div><p className="eyebrow">V2.12 PRODUCTION CONTROL PLANE</p><h2>Jobs · Artifacts · Observability</h2><p>Idempotent research jobs, content-addressed evidence and runtime metrics form the production boundary.</p></div><span className="pill">production primitives</span></div>
   <div className="metrics"><Metric label="Queued jobs" value={0}/><Metric label="Artifacts" value={0}/><Metric label="Requests" value={0}/><Metric label="Network" value={runtime?.invariants.network_disabled_by_default?0:1}/></div>
  </section>
  <section className="universe"><div className="sectionHead"><div><p className="eyebrow">LIVE OBSERVABILITY</p><h2>Mathematical Universe</h2><p>Canonical entities · relations · verification state</p></div><span className="pill">{data.entities.total.toLocaleString()} entities</span></div>
   <div className="viz"><div className="orbit o1"/><div className="orbit o2"/><div className="core">RESEARCH<br/>GRAPH</div>{["Number Theory","Algebra","Analysis","Topology","Geometry","Logic"].map((n,i)=><div key={n} className={"node p"+i} onClick={()=>setQ(n)}>{n}</div>)}</div>
  </section>
  <section className="panel"><div><p className="eyebrow">SYSTEM STATE</p><h2>Knowledge distribution</h2></div><div className="bars">{bars.map(([k,v])=><div className="barRow" key={k}><span>{k}</span><div><i style={{width:Math.min(100,Math.max(4,v/data.entities.total*100*2))+"%"}}/></div><b>{v}</b></div>)}</div></section>
  {selected&&<button className="detail" onClick={()=>setSelected(null)}><b>{selected.name}</b><span>{selected.entity_type} · {selected.status}</span><small>{selected.reason}</small></button>}
 </main>
}
function Metric({label,value}:{label:string;value:number|string}){return <div className="metric"><span>{label}</span><strong>{typeof value==="number"?value.toLocaleString():value}</strong></div>}
