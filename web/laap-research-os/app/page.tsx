"use client";
import {useEffect,useMemo,useState} from "react";
import {Activity,ArrowRight,ArrowUpRight,BadgeCheck,BrainCircuit,Boxes,CheckCircle2,Compass,Database,FlaskConical,Globe2,Network,Search,ShieldCheck,Sparkles,Workflow} from "lucide-react";

type Dashboard={entities:{total:number;by_type:Record<string,number>;by_status:Record<string,number>};edges:number;memory_items:number};
type Hit={entity_id:string;name:string;entity_type:string;status:string;score:number;reason:string};
type AppCandidate={application_id:string;target_system:string;algorithmic_change:string;measurable_metric:string;stage:string;expected_gain:number};
type ResearchState={version:string;engine:string;database:{total:number;accepted:number;rejected:number};gates:{network:boolean;production_mutation:boolean;evidence_required:boolean}};
type RuntimeState={version:string;status:string;components:Record<string,string>;invariants:Record<string,boolean>};
type RuntimeMetrics={requests:number;jobs_enqueued:number;jobs_succeeded:number;jobs_failed:number;evidence_verified:number;uptime_seconds:number};
type ResearchJob={job_id:string;experiment_id:string;status:string;attempts:number;max_attempts:number;created_at:string;worker_id?:string|null};

const fallback:Dashboard={entities:{total:1248,by_type:{THEOREM:382,OBJECT:214,STRUCTURE:176,PROBLEM:91},by_status:{VERIFIED:612,OPEN:304,PROPOSED:227,DISPROVED:105}},edges:3842,memory_items:486};
const modules=[
 ["UNIVERSE","Mathematical Universe","Explore canonical objects, structures and relations.",Globe2],
 ["FRONTIER","Research Frontier","Track open problems, conjectures and research gaps.",Compass],
 ["RESEARCH","Research Lab","Observe active research trajectories and evidence.",FlaskConical],
 ["PROOF","Lean Proof Studio","Inspect formal declarations and verification state.",BadgeCheck],
 ["MEMORY","Research Memory","Replay hypotheses, failures, insights and proof attempts.",BrainCircuit]
];
const stages=["discovery","mechanism","algorithm","benchmark","prototype","deployment"];

export default function Home(){
 const [data,setData]=useState<Dashboard>(fallback); const [q,setQ]=useState(""); const [metrics,setMetrics]=useState<RuntimeMetrics|null>(null); const [jobs,setJobs]=useState<ResearchJob[]>([]); const [hits,setHits]=useState<Hit[]>([]); const [selected,setSelected]=useState<Hit|null>(null); const [apps,setApps]=useState<AppCandidate[]>([]); const [research,setResearch]=useState<ResearchState|null>(null); const [runs,setRuns]=useState<any[]>([]); const [runtime,setRuntime]=useState<RuntimeState|null>(null);
 useEffect(()=>{fetch("/api/v1/dashboard").then(r=>r.ok?r.json():null).then(x=>x&&setData(x)).catch(()=>{});fetch("/api/v1/applications").then(r=>r.ok?r.json():null).then(x=>x&&setApps(x.applications||[])).catch(()=>{});fetch("/api/v1/research/autonomous/status").then(r=>r.ok?r.json():null).then(x=>x&&setResearch(x)).catch(()=>{});fetch("/api/v1/runtime/status").then(r=>r.ok?r.json():null).then(x=>x&&setRuntime(x)).catch(()=>{});fetch("/api/v1/research/autonomous/runs?limit=8").then(r=>r.ok?r.json():null).then(x=>x&&setRuns(x.runs||[])).catch(()=>{});fetch("/api/v1/metrics").then(r=>r.ok?r.json():null).then(x=>x&&setMetrics(x)).catch(()=>{});fetch("/api/v1/research/jobs?limit=8").then(r=>r.ok?r.json():null).then(x=>x&&setJobs(x.jobs||[])).catch(()=>{});},[]);
 async function search(e:React.FormEvent){e.preventDefault();if(!q.trim())return;const r=await fetch("/api/v1/search?q="+encodeURIComponent(q)+"&limit=8");if(r.ok)setHits((await r.json()).hits||[]);}
 const bars=useMemo(()=>Object.entries(data.entities.by_type).slice(0,6),[data]);
 return <main className="shell">
  <header className="topbar glass">
   <div className="brand"><LaapMark mini/><div><strong>LAAP</strong><span>Mathematical Research OS <em>V2.12</em></span></div></div>
   <div className="status"><Activity size={14} strokeWidth={1.8}/><span>RSI research loop</span><b>READY</b></div>
  </header>

  <section className="hero identity-hero">
   <div className="hero-copy">
    <p className="eyebrow">LIVING AGENT APPLICATION PROTOCOL · LAAP</p>
    <h1>Give intelligence<br/><em>a living architecture.</em></h1>
    <p className="lead">LAAP is the digital-life layer above the research operating system: a protocol for persistent agency, cognition, memory, self-improvement and action. MUG supplies its mathematical world model and research engine.</p>
    <div className="identity-pills"><span>PSI · Purpose / Self / Identity</span><span>RSI · Research / Self-Improvement</span><span>Math → Algorithm → Capability</span></div>
   </div>
   <div className="logo-stage" aria-label="LAAP three-dimensional emblem">
    <div className="logo-halo"/>
    <div className="logo-floor"/>
    <div className="logo-3d"><LaapMark/></div>
    <div className="logo-caption"><span>LAAP</span><small>Living Agent Application Protocol</small></div>
   </div>
  </section>

  <section className="mission-grid">
   <article className="mission-card glass"><span className="mission-index">01</span><p className="eyebrow">VISION · 愿景</p><h2>让数学成为下一代智能与科学发现的可计算基础设施。</h2><p>把分散的数学知识、形式证明、研究经验与实验能力组织成一个可检索、可验证、可推演、可执行的数学宇宙，让 AI 从“回答数学问题”走向“持续进行数学研究”。</p></article>
   <article className="mission-card glass"><span className="mission-index">02</span><p className="eyebrow">MISSION · 使命</p><h2>连接数学发现与真实技术能力。</h2><p>发现结构 → 形式化 → 提取机制 → 合成算法假设 → 基准实验 → 能力增量 → 研究记忆 → 下一轮假设，形成可审计、可复现的研究闭环。</p></article>
   <article className="mission-card glass wide"><span className="mission-index"><Network size={14} strokeWidth={1.5}/>03</span><p className="eyebrow">NORTH STAR · 北极星</p><h2>Mathematics → Algorithms → AI → New Tools → New Science → New Mathematics</h2><div className="mission-flow"><span>Mathematical Universe</span><ArrowRight/><span>AI Researchers</span><ArrowRight/><span>Verified Evidence</span><ArrowRight/><span>Capability</span><ArrowRight/><span>New Questions</span></div></article>
  </section>

  <section className="hero research-hero"><p className="eyebrow">RESEARCH OPERATING SYSTEM</p><h1>From mathematical discovery<br/>to technological capability.</h1><p className="lead">A unified system for discovery, formal verification, research trajectories, mathematical memory and the translation of proofs into falsifiable engineering experiments.</p>
   <form className="search" onSubmit={search}><Search className="searchIcon" size={19} strokeWidth={1.7}/><input value={q} onChange={e=>setQ(e.target.value)} placeholder="Search the mathematical universe…" aria-label="Search mathematics"/><button className="iconButton"><span>Search</span><ArrowUpRight size={15} strokeWidth={1.8}/></button></form>
   {hits.length>0&&<div className="results">{hits.map(h=><button key={h.entity_id} onClick={()=>setSelected(h)}><b>{h.name}</b><span>{h.entity_type} · {h.status} · {h.score.toFixed(2)}</span></button>)}</div>}
  </section>

  <section className="metrics"><Metric label="Canonical entities" value={data.entities.total}/><Metric label="Graph relations" value={data.edges}/><Metric label="Research memory" value={data.memory_items}/><Metric label="Verified" value={data.entities.by_status?.VERIFIED||0}/></section>
  <section className="grid">{modules.map(([label,title,desc,Icon])=><article key={label} className="card iconCard"><div className="moduleIcon"><Icon size={20} strokeWidth={1.65}/></div><div className="tag">{label}</div><h2>{title}</h2><p>{desc}</p><button className="textButton" onClick={()=>setQ(title.replace("Mathematical ",""))}>Explore <ArrowUpRight size={15} strokeWidth={1.8}/></button></article>)}</section>

  <section className="panel translation"><div className="sectionHead"><div><p className="eyebrow">MATH → TECHNOLOGY</p><h2>Application Translation Engine</h2><p>A proof is not a product. We extract a mechanism, define an algorithmic hypothesis, benchmark it, then gate prototype and deployment with evidence.</p></div><span className="pill"><Boxes size={13} strokeWidth={1.7}/>{apps.length} candidates</span></div>
   <div className="pipeline">{stages.map((s,i)=><div key={s} className="stage"><b>{String(i+1).padStart(2,"0")}</b><span>{s}</span>{i<stages.length-1&&<ArrowRight className="stageArrow" size={15} strokeWidth={1.6}/>}</div>)}</div>
   <div className="applicationGrid">{apps.map(a=><article className="appCard" key={a.application_id}><div className="tag">{a.stage.toUpperCase()}</div><h3>{a.target_system}</h3><p>{a.algorithmic_change}</p><small>Metric: {a.measurable_metric} · Expected delta: +{Math.round(a.expected_gain*100)}%</small></article>)}</div>
  </section>

  <section className="panel"><div className="sectionHead"><div><p className="eyebrow">V2.12 UNIFIED RUNTIME</p><h2>Research Infrastructure Health</h2><p>One control plane connects mathematical research, technology translation, experiments, evidence, memory and RSI.</p></div><span className="pill"><Activity size={13} strokeWidth={1.7}/>{runtime?.status||"loading"}</span></div>
   <div className="metrics"><Metric label="Runtime" value={runtime?.version||"—"}/><Metric label="Components" value={Object.keys(runtime?.components||{}).length}/><Metric label="Audit log" value={runtime?.invariants.audit_log_enabled?"ON":"OFF"}/><Metric label="Production mutation" value={runtime?.invariants.production_mutation_disabled?"BLOCKED":"CHECK"}/></div>
   <div className="applicationGrid">{Object.entries(runtime?.components||{}).map(([k,v])=><article className="appCard" key={k}><div className="tag">{String(v).toUpperCase()}</div><h3>{k}</h3><p>Unified runtime component</p></article>)}</div>
  </section>

  <section className="panel"><div className="sectionHead"><div><p className="eyebrow">V2.10 AUTONOMOUS RESEARCH</p><h2>Experiment Control Plane</h2><p>Frontend → API → SQLite → isolated research workers → evidence → capability delta → RSI.</p></div><span className="pill"><Workflow size={13} strokeWidth={1.7}/>{research?.engine||"loading"}</span></div>
   <div className="metrics"><Metric label="Persisted runs" value={research?.database.total||0}/><Metric label="Accepted" value={research?.database.accepted||0}/><Metric label="Rejected" value={research?.database.rejected||0}/><Metric label="Network" value={research?.gates.network?1:0}/></div>
   <div className="applicationGrid">{runs.length?runs.map((r)=><article className="appCard" key={r.run_id}><div className="tag">{r.status.toUpperCase()}</div><h3>{r.run_id}</h3><p>{r.problem_id} · {r.plan_id}</p><small>Evidence: {r.evidence_id||"pending"} · Delta: {JSON.stringify(JSON.parse(r.capability_delta_json||"{}"))}</small></article>):<article className="appCard"><div className="tag">READY</div><h3>No experiments persisted yet</h3><p>Create a plan from the API or research agent; the same state will appear here.</p></article>}</div>
  </section>

  <section className="panel"><div className="sectionHead"><div><p className="eyebrow">V2.12 PRODUCTION CONTROL PLANE</p><h2>Jobs · Artifacts · Observability</h2><p>Idempotent research jobs, content-addressed evidence and runtime metrics form the production boundary.</p></div><span className="pill"><ShieldCheck size={13} strokeWidth={1.7}/>production primitives</span></div>
   <div className="metrics"><Metric label="Queued jobs" value={jobs.filter(j=>j.status==="QUEUED").length}/><Metric label="Artifacts" value={metrics?.evidence_verified||0}/><Metric label="Requests" value={metrics?.requests||0}/><Metric label="Network" value={runtime?.invariants.network_disabled_by_default?"OFF":"CHECK"}/></div><div className="jobRail">{jobs.length?jobs.map(j=><div className="jobChip" key={j.job_id}><i className={"dot "+j.status.toLowerCase()}/><span>{j.experiment_id}</span><b>{j.status}</b></div>):<div className="jobEmpty"><CheckCircle2 size={15} strokeWidth={1.6}/>No persisted jobs · execution plane is standing by</div>}</div>
  </section>

  <section className="universe"><div className="sectionHead"><div><p className="eyebrow"><Activity size={13} strokeWidth={1.7}/> LIVE OBSERVABILITY</p><h2>Mathematical Universe</h2><p>Canonical entities · relations · verification state</p></div><span className="pill"><Network size={13} strokeWidth={1.7}/>{data.entities.total.toLocaleString()} entities</span></div>
   <div className="viz"><div className="orbit o1"/><div className="orbit o2"/><div className="core"><Network size={25} strokeWidth={1.35}/><span>RESEARCH<br/>GRAPH</span></div>{["Number Theory","Algebra","Analysis","Topology","Geometry","Logic"].map((n,i)=><div key={n} className={"node p"+i} onClick={()=>setQ(n)}>{n}</div>)}</div>
  </section>

  <section className="panel"><div><p className="eyebrow"><Database size={13} strokeWidth={1.7}/> SYSTEM STATE</p><h2>Knowledge distribution</h2></div><div className="bars">{bars.map(([k,v])=><div className="barRow" key={k}><span>{k}</span><div><i style={{width:Math.min(100,Math.max(4,v/data.entities.total*100*2))+"%"}}/></div><b>{v}</b></div>)}</div></section>
  {selected&&<button className="detail" onClick={()=>setSelected(null)}><b>{selected.name}</b><span>{selected.entity_type} · {selected.status}</span><small>{selected.reason}</small></button>}
 </main>
}

function Metric({label,value}:{label:string;value:number|string}){return <div className="metric"><span>{label}</span><strong>{typeof value==="number"?value.toLocaleString():value}</strong></div>}

function LaapMark({mini=false}:{mini?:boolean}){
 return <svg className={mini?"laap-mark mini":"laap-mark"} viewBox="0 0 800 260" role={mini?"img":undefined} aria-label={mini?"LAAP logo":undefined}>
  <defs>
   <linearGradient id="laapChrome" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#ffffff"/><stop offset=".42" stopColor="#cbd5df"/><stop offset=".68" stopColor="#ffffff"/><stop offset="1" stopColor="#7d8a96"/></linearGradient>
   <linearGradient id="laapEdge" x1="0" y1="0" x2="1" y2="0"><stop stopColor="#79ddff"/><stop offset=".5" stopColor="#ffffff"/><stop offset="1" stopColor="#4ca7d4"/></linearGradient>
   <filter id="laapShadow"><feDropShadow dx="0" dy="14" stdDeviation="12" floodColor="#000000" floodOpacity=".7"/></filter>
  </defs>
  <g transform="translate(0 8)" opacity=".75" filter="url(#laapShadow)">
   <path className="logo-extrude" d="M42 42H112V184H214L238 218H42Q24 218 24 200V60Q24 42 42 42ZM210 218L319 42H381L491 218H414L385 169H285L256 218ZM438 218L542 42H604L706 218H629L603 169H509L482 218ZM592 42H744Q774 42 774 72V132Q774 162 744 162H652V218H592V42ZM652 91V114H715V91Z"/>
  </g>
  <g>
   <path className="logo-face" d="M42 32H112V174H214L238 208H42Q24 208 24 190V50Q24 32 42 32ZM210 208L319 32H381L491 208H414L385 159H285L256 208ZM438 208L542 32H604L706 208H629L603 159H509L482 208ZM592 32H744Q774 32 774 62V122Q774 152 744 152H652V208H592V32ZM652 81V104H715V81Z" fill="url(#laapChrome)" stroke="url(#laapEdge)" strokeWidth="5" strokeLinejoin="round"/>
   <path d="M42 43H102V165H228M293 150H377M521 150H596M607 43H744Q761 43 761 62V121Q761 139 744 139H652" fill="none" stroke="rgba(255,255,255,.78)" strokeWidth="4" strokeLinecap="round"/>
   <path d="M42 198H240M278 198L319 143M452 198L542 43M604 198H640" fill="none" stroke="#5cd6ff" strokeWidth="4" strokeLinecap="round" opacity=".75"/>
   <g className="logo-tech"><circle cx="246" cy="190" r="5"/><circle cx="522" cy="190" r="5"/><circle cx="768" cy="122" r="4"/><circle cx="318" cy="30" r="5"/></g>
  </g>
 </svg>
}
