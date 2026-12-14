"use client";

import {useEffect,useMemo,useState} from "react";
import {AnimatePresence,motion,useReducedMotion} from "motion/react";
import type {LucideIcon} from "lucide-react";
import {Activity,ArrowRight,ArrowUpRight,BadgeCheck,BrainCircuit,Boxes,CheckCircle2,Compass,Database,FlaskConical,Globe2,Network,Search,ShieldCheck,Sparkles,Gauge,Workflow,Zap,Volume2,Image as ImageIcon,Video,PanelTop,FileJson} from "lucide-react";

type Dashboard={entities:{total:number;by_type:Record<string,number>;by_status:Record<string,number>};edges:number;memory_items:number};
type Hit={entity_id:string;name:string;entity_type:string;status:string;score:number;reason:string};
type AppCandidate={application_id:string;target_system:string;algorithmic_change:string;measurable_metric:string;stage:string;expected_gain:number};
type ResearchState={version:string;engine:string;database:{total:number;accepted:number;rejected:number};gates:{network:boolean;production_mutation:boolean;evidence_required:boolean}};
type RuntimeState={version:string;status:string;components:Record<string,string>;invariants:Record<string,boolean>};
type RuntimeMetrics={requests:number;jobs_enqueued:number;jobs_succeeded:number;jobs_failed:number;evidence_verified:number;uptime_seconds:number};
type ResearchJob={job_id:string;experiment_id:string;status:string;attempts:number;max_attempts:number;created_at:string;worker_id?:string|null};
type ResearchEvent={event_id:string;event_type:string;stage:string;subject_id:string;occurred_at:string;trace_id:string};
type AgentPresence={agent_id:string;role:string;stage:string;status:string;subject_id:string|null;last_event_at:string|null;trace_id:string|null};
type MotionEvent={event_id:string;kind:string;stage:string;subject_id:string;trace_id:string};
type MUGNode={node_id:string;kind:string;label:string;canonical_id:string;status:string;revision:string};
type MUGEdge={source:string;target:string;kind:string;weight:number;revision:string};
type CapabilitySnapshot={snapshot_id:string;node_id:string|null;benchmark_id:string;metric:string;baseline_score:number;candidate_score:number;absolute_delta:number;relative_delta:number;confidence:number;evidence_refs:string[];trace_id:string|null;created_at:string}; type Provenance={provenance_id:string;node_id:string|null;stage:string;subject_id:string;event_id:string|null;trace_id:string|null;artifact_id:string|null;evidence_digest:string|null;metadata:Record<string,unknown>;created_at:string};
type NodeWorld={node:MUGNode;relations:{nodes:MUGNode[];edges:MUGEdge[]};research:{events:ResearchEvent[];agents:AgentPresence[]};proof:{formal_status:string;verified:number;failed:number};technology:{hypotheses:number;benchmarks:number;measured_deltas:number;best_delta:number|null;status:string};capability:CapabilitySnapshot[];provenance:Provenance[]};

const fallback:Dashboard={entities:{total:1248,by_type:{THEOREM:382,OBJECT:214,STRUCTURE:176,PROBLEM:91},by_status:{VERIFIED:612,OPEN:304,PROPOSED:227,DISPROVED:105}},edges:3842,memory_items:486};
const modules:{label:string;title:string;desc:string;icon:LucideIcon;visual:string}[]=[
 {label:"UNIVERSE",title:"Mathematical Universe",desc:"Explore canonical objects, structures and relations.",icon:Globe2,visual:"/visuals/mathematical-universe.svg"},
 {label:"FRONTIER",title:"Research Frontier",desc:"Track open problems, conjectures and research gaps.",icon:Compass,visual:"/visuals/research-wave.svg"},
 {label:"RESEARCH",title:"Research Lab",desc:"Observe active research trajectories and evidence.",icon:FlaskConical,visual:"/visuals/research-wave.svg"},
 {label:"PROOF",title:"Lean Proof Studio",desc:"Inspect formal declarations and verification state.",icon:BadgeCheck,visual:"/visuals/proof-lattice.svg"},
 {label:"MEMORY",title:"Research Memory",desc:"Replay hypotheses, failures, insights and proof attempts.",icon:BrainCircuit,visual:"/visuals/mathematical-universe.svg"}
];
const stages=["discovery","mechanism","algorithm","benchmark","prototype","deployment"];

const spring={type:"spring" as const,stiffness:220,damping:24,mass:.7};
const reveal={hidden:{opacity:0,y:24},show:{opacity:1,y:0,transition:{...spring,duration:.55}}};

export default function Home(){
 const reduced=useReducedMotion();
 const [data,setData]=useState<Dashboard>(fallback);
 const [q,setQ]=useState("");
 const [metrics,setMetrics]=useState<RuntimeMetrics|null>(null);
 const [jobs,setJobs]=useState<ResearchJob[]>([]);
 const [events,setEvents]=useState<ResearchEvent[]>([]);
 const [agents,setAgents]=useState<AgentPresence[]>([]);
 const [motionEvents,setMotionEvents]=useState<MotionEvent[]>([]);
 const [universeNodes,setUniverseNodes]=useState<MUGNode[]>([]);
 const [universeEdges,setUniverseEdges]=useState<MUGEdge[]>([]);
 const [activeNode,setActiveNode]=useState<string|null>(null);
 const [nodeWorld,setNodeWorld]=useState<NodeWorld|null>(null);
 const [worldLoading,setWorldLoading]=useState(false);
 const [actionState,setActionState]=useState<string|null>(null);
 const runResearchAction=async(action:string)=>{if(!activeNode)return;setActionState(action);try{const r=await fetch("/api/v1/research/actions",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({node_id:activeNode,action})});if(r.ok){await r.json();setQ(action+" "+(nodeWorld?.node.label||activeNode));setActionState("queued");setTimeout(()=>setActionState(null),1800)}else setActionState("error")}catch{setActionState("error")}};
 const [capabilityHistory,setCapabilityHistory]=useState<CapabilitySnapshot[]>([]);
 const [provenanceHistory,setProvenanceHistory]=useState<Provenance[]>([]);
 const [worldTab,setWorldTab]=useState<"overview"|"proof"|"technology"|"timeline">("overview");
 const [hits,setHits]=useState<Hit[]>([]);
 const [selected,setSelected]=useState<Hit|null>(null);
 const [apps,setApps]=useState<AppCandidate[]>([]);
 const [research,setResearch]=useState<ResearchState|null>(null);
 const [runs,setRuns]=useState<any[]>([]);
 const [runtime,setRuntime]=useState<RuntimeState|null>(null);
 const [commandOpen,setCommandOpen]=useState(false);
 const [outputModalities,setOutputModalities]=useState<string[]>(["text"]);
 const [outputStatus,setOutputStatus]=useState<string|null>(null);
 const [outputCapabilities,setOutputCapabilities]=useState<Record<string,{registered:boolean;status:string}>>({});
 const [outputResult,setOutputResult]=useState<any>(null);
 const toggleOutput=(modality:string)=>setOutputModalities(v=>v.includes(modality)?v.filter(x=>x!==modality):[...v,modality]);
 const createMultimodalOutput=async()=>{if(!outputModalities.length){setOutputStatus("select at least one modality");return;}setOutputStatus("preparing");setOutputResult(null);try{const r=await fetch("/api/v1/life/living-research/output",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({content:q||"LAAP research status and current mathematical research trajectory",modalities:outputModalities,style:"premium-scientific",locale:"zh-CN"})});if(!r.ok)throw new Error("output failed");setOutputResult(await r.json());setOutputStatus("prepared")}catch{setOutputStatus("error")}};
 useEffect(()=>{
  const onKey=(e:KeyboardEvent)=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==="k"){e.preventDefault();setCommandOpen(v=>!v)}if(e.key==="Escape")setCommandOpen(false)};
  window.addEventListener("keydown",onKey);
  return()=>window.removeEventListener("keydown",onKey);
 },[]);
 useEffect(()=>{
  fetch("/api/v1/multimodal/capabilities").then(r=>r.ok?r.json():null).then(x=>x&&setOutputCapabilities(x)).catch(()=>{});
  fetch("/api/v1/dashboard").then(r=>r.ok?r.json():null).then(x=>x&&setData(x)).catch(()=>{});
  fetch("/api/v1/applications").then(r=>r.ok?r.json():null).then(x=>x&&setApps(x.applications||[])).catch(()=>{});
  fetch("/api/v1/research/autonomous/status").then(r=>r.ok?r.json():null).then(x=>x&&setResearch(x)).catch(()=>{});
  fetch("/api/v1/runtime/status").then(r=>r.ok?r.json():null).then(x=>x&&setRuntime(x)).catch(()=>{});
  fetch("/api/v1/research/autonomous/runs?limit=8").then(r=>r.ok?r.json():null).then(x=>x&&setRuns(x.runs||[])).catch(()=>{});
  fetch("/api/v1/metrics").then(r=>r.ok?r.json():null).then(x=>x&&setMetrics(x)).catch(()=>{});
  const refresh=()=>{
   fetch("/api/v1/metrics").then(r=>r.ok?r.json():null).then(x=>x&&setMetrics(x)).catch(()=>{});
   fetch("/api/v1/research/jobs?limit=8").then(r=>r.ok?r.json():null).then(x=>x&&setJobs(x.jobs||[])).catch(()=>{});
   fetch("/api/v1/runtime/status").then(r=>r.ok?r.json():null).then(x=>x&&setRuntime(x)).catch(()=>{});
   fetch("/api/v1/runtime/events?limit=8").then(r=>r.ok?r.json():null).then(x=>x&&setEvents(x.events||[])).catch(()=>{});
   fetch("/api/v1/research/agents?limit=100").then(r=>r.ok?r.json():null).then(x=>x&&setAgents(x.agents||[])).catch(()=>{});
   fetch("/api/v1/runtime/events?limit=20").then(r=>r.ok?r.json():null).then(x=>x&&setMotionEvents((x.events||[]).map((e:ResearchEvent)=>({event_id:e.event_id,kind:e.event_type,stage:e.stage,subject_id:e.subject_id,trace_id:e.trace_id})))).catch(()=>{});
   fetch("/api/v1/capability/history?limit=20").then(r=>r.ok?r.json():null).then(x=>x&&setCapabilityHistory(x.snapshots||[])).catch(()=>{}); fetch("/api/v1/research/provenance?limit=40").then(r=>r.ok?r.json():null).then(x=>x&&setProvenanceHistory(x.provenance||[])).catch(()=>{});   fetch("/api/v1/mug/universe?limit=180").then(r=>r.ok?r.json():null).then(x=>{if(x){setUniverseNodes(x.nodes||[]);setUniverseEdges(x.edges||[]);}}).catch(()=>{});
  };
  const timer=window.setInterval(refresh,5000);
  return()=>window.clearInterval(timer);
 },[]);
 useEffect(()=>{if(!activeNode){setNodeWorld(null);return;}setWorldLoading(true);fetch("/api/v1/mug/nodes/"+encodeURIComponent(activeNode)+"/world?event_limit=12").then(r=>r.ok?r.json():null).then(x=>setNodeWorld(x)).catch(()=>setNodeWorld(null)).finally(()=>setWorldLoading(false));},[activeNode]);
 async function search(e:React.FormEvent){e.preventDefault();if(!q.trim())return;const r=await fetch("/api/v1/search?q="+encodeURIComponent(q)+"&limit=8");if(r.ok)setHits((await r.json()).hits||[]);}
 const bars=useMemo(()=>Object.entries(data.entities.by_type).slice(0,6),[data]);

 return <main className="shell">
  <header className="topbar glass">
   <div className="brand"><LaapMark mini/><div><strong>LAAP</strong><span>Mathematical Research OS <em>V2.13</em></span></div></div>
   <div className="topActions"><button className="commandTrigger glass" onClick={()=>setCommandOpen(true)} aria-label="Open command palette"><Search size={14}/><span>Command</span><kbd>⌘K</kbd></button><div className="status"><Activity size={14}/><span>RSI research loop</span><b>READY</b></div></div>
  </header>

  <motion.section className="hero identity-hero" initial={reduced?false:"hidden"} animate={reduced?"show":"show"} variants={reveal}>
   <div className="hero-copy">
    <p className="eyebrow"><Sparkles size={13}/> LIVING AGENT APPLICATION PROTOCOL</p>
    <h1>Give intelligence<br/><em>a living architecture.</em></h1>
    <p className="lead">LAAP is the digital-life layer above the research operating system: a protocol for persistent agency, cognition, memory, self-improvement and action. MUG supplies its mathematical world model and research engine.</p>
    <div className="identity-pills"><span>PSI · Purpose / Self / Identity</span><span>RSI · Research / Self-Improvement</span><span>Math · Algorithm · Capability</span></div>
   </div>
   <div className="logo-stage" aria-label="LAAP three-dimensional emblem">
    <div className="logo-halo"/><div className="logo-floor"/>
    <motion.div className="logo-3d" animate={reduced?{}:{y:[0,-12,0],rotateX:[12,9,12],rotateY:[-9,-6,-9]}} transition={{duration:7,repeat:Infinity,ease:"easeInOut"}}><LaapMark/></motion.div>
    <div className="logo-caption"><span>LAAP</span><small>Living Agent Application Protocol</small></div>
   </div>
  </motion.section>

  <Reveal>
   <section className="panel glass multimodalPanel">
    <SectionHead eyebrow="LAAP V4.1 · MULTIMODAL OUTPUT" title="One cognition, many ways to express it." text="Text, speech, image, video, structured data and spatial UI are routed through one auditable output contract." icon={Sparkles} pill={outputStatus||"ready"}/>
    <div className="outputComposer">
      <div className="outputModes">{[["text","Text",FileJson],["speech","Speech",Volume2],["image","Image",ImageIcon],["video","Video",Video],["ui_state","Spatial UI",PanelTop]].map(([id,label,Icon])=><button key={id as string} className={outputModalities.includes(id as string)?"outputMode active":"outputMode"} onClick={()=>toggleOutput(id as string)}><Icon size={15}/><span>{label}</span><small>{outputCapabilities[id as string]?.status||"adapter"}</small></button>)}</div>
      <div className="outputComposerBottom"><div><span className="tag">OUTPUT SOURCE</span><p>{q||"Current LAAP research state"}</p></div><button className="textButton" onClick={createMultimodalOutput}>Prepare output <ArrowUpRight size={15}/></button></div>
      {outputResult&&<div className="outputResult"><div><b>{outputResult.artifacts?.length||0} artifacts prepared</b><small>{outputResult.digest}</small></div>{outputResult.artifacts?.map((a:any)=><span key={a.artifact_id}>{a.modality.toUpperCase()} · {a.status}</span>)}</div>}
    </div>
   </section>
  </Reveal>

  <section className="mission-grid">
   <Reveal><MissionCard n="01" icon={Sparkles} eyebrow="VISION · 愿景" title="让数学成为下一代智能与科学发现的可计算基础设施。" body="把分散的数学知识、形式证明、研究经验与实验能力组织成一个可检索、可验证、可推演、可执行的数学宇宙，让 AI 从回答数学问题走向持续进行数学研究。"/></Reveal>
   <Reveal delay={.08}><MissionCard n="02" icon={Workflow} eyebrow="MISSION · 使命" title="连接数学发现与真实技术能力。" body="发现结构、形式化、提取机制、合成算法假设、基准实验、能力增量、研究记忆、下一轮假设，形成可审计、可复现的研究闭环。"/></Reveal>
   <Reveal delay={.14} wide><MissionCard n="03" icon={Network} eyebrow="NORTH STAR · 北极星" title="Mathematics to Algorithms to AI to New Tools to New Science to New Mathematics" body="MUG 不只是数学数据库，而是数学智能与技术转化引擎。每一次可靠发现都应该产生新的研究问题、新的算法可能性和新的能力边界。"><div className="mission-flow">{["Mathematical Universe","AI Researchers","Verified Evidence","Capability","New Questions"].map((x,i)=><span key={x}><b>{String(i+1).padStart(2,"0")}</b>{x}{i<4&&<ArrowRight/>}</span>)}</div></MissionCard></Reveal>
  </section>

  <Reveal>
   <section className="hero research-hero">
    <div className="hero-badge"><Zap size={13}/> RESEARCH COMMAND CENTER</div>
    <h1>From mathematical discovery<br/>to technological capability.</h1>
    <p className="lead">A unified system for discovery, formal verification, research trajectories, mathematical memory and the translation of proofs into falsifiable engineering experiments.</p>
    <form className="search glass" onSubmit={search}><Search className="searchIcon" size={19}/><input value={q} onChange={e=>setQ(e.target.value)} placeholder="Search the mathematical universe…" aria-label="Search mathematics"/><button className="iconButton" type="submit"><span>Search</span><ArrowUpRight size={15}/></button></form>
    <AnimatePresence>{hits.length>0&&<motion.div className="results glass" initial={{opacity:0,y:8}} animate={{opacity:1,y:0}} exit={{opacity:0,y:-8}}>{hits.map(h=><button key={h.entity_id} onClick={()=>setSelected(h)}><b>{h.name}</b><span>{h.entity_type} · {h.status} · {h.score.toFixed(2)}</span></button>)}</motion.div>}</AnimatePresence>
   </section>
  </Reveal>

  <AnimatePresence>{motionEvents.slice(0,1).map(e=><motion.div key={e.event_id} className="motionToast glass" initial={{opacity:0,y:-14,scale:.96}} animate={{opacity:1,y:0,scale:1}} exit={{opacity:0,y:-10}}><span className={"semanticOrb "+e.stage}><i/></span><div><b>{motionLabel(e.kind)}</b><small>{e.subject_id} · {e.stage.toUpperCase()}</small></div><span className="motionPulse"/></motion.div>)}</AnimatePresence>\n\n  <section className="metrics">{[["Canonical entities",data.entities.total],["Graph relations",data.edges],["Research memory",data.memory_items],["Verified",data.entities.by_status?.VERIFIED||0]].map(([label,value],i)=><Reveal key={String(label)} delay={i*.04}><Metric label={String(label)} value={value as number}/></Reveal>)}</section>

  <section className="grid">
   {modules.map((m,i)=><Reveal key={m.label} delay={i*.05}><VisualCard {...m} onExplore={()=>setQ(m.title.replace("Mathematical ",""))}/></Reveal>)}
  </section>

  <Reveal>
   <section className="panel translation glass">
    <SectionHead eyebrow="MATH · TECHNOLOGY" title="Application Translation Engine" text="A proof is not a product. We extract a mechanism, define an algorithmic hypothesis, benchmark it, then gate prototype and deployment with evidence." icon={Boxes} pill={apps.length+" candidates"}/>
    <div className="pipeline">{stages.map((s,i)=><div key={s} className="stage"><b>{String(i+1).padStart(2,"0")}</b><span>{s}</span>{i<stages.length-1&&<ArrowRight className="stageArrow" size={15}/>}</div>)}</div>
    <div className="applicationGrid">{apps.map(a=><motion.article className="appCard glass" key={a.application_id} whileHover={reduced?{}:{y:-4,scale:1.01}} transition={spring}><div className="tag">{a.stage.toUpperCase()}</div><h3>{a.target_system}</h3><p>{a.algorithmic_change}</p><small>Metric: {a.measurable_metric} · Expected delta: +{Math.round(a.expected_gain*100)}%</small></motion.article>)}</div>
   </section>
  </Reveal>

  <Reveal>
   <section className="panel glass">
    <SectionHead eyebrow="V2.12 · UNIFIED RUNTIME" title="Research Infrastructure Health" text="One control plane connects mathematical research, technology translation, experiments, evidence, memory and RSI." icon={Activity} pill={runtime?.status||"loading"}/>
    <div className="metrics innerMetrics"><Metric label="Runtime" value={runtime?.version||"—"}/><Metric label="Components" value={Object.keys(runtime?.components||{}).length}/><Metric label="Audit log" value={runtime?.invariants.audit_log_enabled?"ON":"OFF"}/><Metric label="Production mutation" value={runtime?.invariants.production_mutation_disabled?"BLOCKED":"CHECK"}/></div>
    <div className="applicationGrid">{Object.entries(runtime?.components||{}).map(([k,v])=><article className="appCard glass" key={k}><div className="tag">{String(v).toUpperCase()}</div><h3>{k}</h3><p>Unified runtime component</p></article>)}</div>
   </section>
  </Reveal>

  <Reveal>
   <section className="panel glass">
    <SectionHead eyebrow="V2.10 · AUTONOMOUS RESEARCH" title="Experiment Control Plane" text="Frontend to API to SQLite to isolated research workers to evidence to capability delta to RSI." icon={Workflow} pill={research?.engine||"loading"}/>
    <div className="metrics innerMetrics"><Metric label="Persisted runs" value={research?.database.total||0}/><Metric label="Accepted" value={research?.database.accepted||0}/><Metric label="Rejected" value={research?.database.rejected||0}/><Metric label="Network" value={research?.gates.network?1:0}/></div>
    <div className="applicationGrid">{runs.length?runs.map(r=><article className="appCard glass" key={r.run_id}><div className="tag">{r.status.toUpperCase()}</div><h3>{r.run_id}</h3><p>{r.problem_id} · {r.plan_id}</p><small>Evidence: {r.evidence_id||"pending"}</small></article>):<article className="appCard glass"><div className="tag">READY</div><h3>No experiments persisted yet</h3><p>Create a plan from the API or research agent; the same state will appear here.</p></article>}</div>
   </section>
  </Reveal>

  <Reveal>
   <section className="panel glass agentPanel">
    <SectionHead eyebrow="RESEARCH AGENTS · LIVE PRESENCE" title="A living research team." text="Agent state is projected from the same auditable runtime event stream used by the control plane." icon={BrainCircuit} pill={agents.filter(a=>a.status==="active").length+" active"}/>
    <div className="agentGrid">{agents.map((a,i)=><motion.article key={a.agent_id} className={"agentCard glass "+a.status} whileHover={reduced?{}:{y:-3}} transition={spring} animate={a.status==="active"&&!reduced?{y:[0,-2,0]}:{}}><div className="agentTop"><span className={"agentOrb "+a.status}><i/></span><span className="tag">{a.stage.toUpperCase()}</span><b>{a.status.toUpperCase()}</b></div><h3>{a.role}</h3><p>{a.subject_id||"Awaiting a research trajectory."}</p><small>{a.trace_id?"TRACE "+a.trace_id:"Standby · awaiting runtime event"}</small></motion.article>)}</div>
   </section>
  </Reveal>
  <Reveal>
   <section className="panel glass timelinePanel">
    <SectionHead eyebrow="LIVE RESEARCH TIMELINE" title="The system is thinking in public." text="An auditable stream of discovery, proof, experiment, evidence and runtime state." icon={Activity} pill={events.length+" recent events"}/>
    <div className="timeline">{events.length?events.map((e,i)=><motion.div className="timelineItem" key={e.event_id} initial={reduced?false:{opacity:0,x:-8}} animate={{opacity:1,x:0}} transition={{delay:i*.035}}><span className="timelineRail"><i/></span><div className="timelineBody"><div><b>{e.event_type.replaceAll("."," · ").toUpperCase()}</b><span>{new Date(e.occurred_at).toLocaleTimeString([], {hour:"2-digit",minute:"2-digit",second:"2-digit"})}</span></div><p>{e.subject_id}</p><small>{e.stage.toUpperCase()} · TRACE {e.trace_id}</small></div></motion.div>):<div className="jobEmpty"><Activity size={15}/>No runtime events yet · research stream is standing by</div>}</div>
   </section>
  </Reveal>
  <Reveal>
   <section className="panel glass">
    <SectionHead eyebrow="V2.12 · PRODUCTION CONTROL PLANE" title="Jobs · Artifacts · Observability" text="Idempotent research jobs, content-addressed evidence and runtime metrics form the production boundary." icon={ShieldCheck} pill="production primitives"/>
    <div className="metrics innerMetrics"><Metric label="Queued jobs" value={jobs.filter(j=>j.status==="QUEUED").length}/><Metric label="Evidence" value={metrics?.evidence_verified||0}/><Metric label="Requests" value={metrics?.requests||0}/><Metric label="Network" value={runtime?.invariants.network_disabled_by_default?"OFF":"CHECK"}/></div>
    <div className="jobRail">{jobs.length?jobs.map(j=><motion.div className="jobChip glass" key={j.job_id} whileHover={reduced?{}:{x:3}}><i className={"dot "+j.status.toLowerCase()}/><span>{j.experiment_id}</span><b>{j.status}</b></motion.div>):<div className="jobEmpty"><CheckCircle2 size={15}/>No persisted jobs · execution plane is standing by</div>}</div>
   </section>
  </Reveal>

  <Reveal>
   <section className="universe glass universe2">
    <SectionHead eyebrow="MUG · MATHEMATICAL UNIVERSE 2.0" title="A living map of mathematical knowledge." text="The universe is now projected from the MUG graph API. Research activity highlights the objects currently touched by the runtime." icon={Network} pill={universeNodes.length?universeNodes.length.toLocaleString()+" live nodes":"loading graph"}/>
    <div className="universeStage">
      <div className="universeGrid"/><div className="universeAura"/><div className="orbit o1"/><div className="orbit o2"/>
      <div className="universeCore"><Network size={23}/><span>MUG<br/><b>KNOWLEDGE CORE</b></span></div>
      <svg className="graphLinks" viewBox="0 0 1000 520" preserveAspectRatio="none" aria-hidden="true">{universeEdges.slice(0,80).map((e,i)=>{const s=universeNodes.find(n=>n.node_id===e.source),t=universeNodes.find(n=>n.node_id===e.target);if(!s||!t)return null;const a=(stablePoint(s.node_id,i)),b=(stablePoint(t.node_id,i+7));return <line key={e.source+e.target+i} x1={a.x} y1={a.y} x2={b.x} y2={b.y} className={activeNode&&(e.source===activeNode||e.target===activeNode)?"link activeLink":"link"}/>})}</svg>
      {universeNodes.slice(0,42).map((n,i)=>{const p=stablePoint(n.node_id,i);const active=activeNode===n.node_id;return <motion.button key={n.node_id} className={"graphNode "+(active?"selected":"")+" "+n.kind} style={{left:p.x+"%",top:p.y+"%"}} onClick={()=>{setActiveNode(n.node_id);setQ(n.label)}} whileHover={reduced?{}:{scale:1.18}} transition={spring}><span className="graphDot"/><b>{n.label||n.node_id}</b><small>{n.kind} · {n.status}</small></motion.button>})}
    </div>
    <AnimatePresence>{activeNode&&<motion.aside className="nodeWorld glass" initial={{opacity:0,x:18}} animate={{opacity:1,x:0}} exit={{opacity:0,x:18}} aria-label="Mathematical node research world">{worldLoading?<div className="worldLoading"><Activity size={16}/>Loading research world…</div>:nodeWorld?<><div className="worldHeader"><div><span className="tag">{nodeWorld.node.kind.toUpperCase()}</span><h3>{nodeWorld.node.label}</h3><p>{nodeWorld.node.canonical_id}</p></div><button onClick={()=>setActiveNode(null)} aria-label="Close research world"><CheckCircle2 size={16}/></button></div><div className="worldActions"><button onClick={()=>runResearchAction("explore")}><Search size={13}/>Explore</button><button onClick={()=>runResearchAction("prove")}><BadgeCheck size={13}/>Prove</button><button onClick={()=>runResearchAction("research")}><FlaskConical size={13}/>Research</button><button onClick={()=>runResearchAction("benchmark")}><Gauge size={13}/>Benchmark</button><button onClick={()=>runResearchAction("verify")}><ShieldCheck size={13}/>Verify</button></div><div className="worldStats"><div><b>{nodeWorld.relations.nodes.length}</b><span>relations</span></div><div><b>{nodeWorld.research.events.length}</b><span>events</span></div><div><b>{nodeWorld.research.agents.length}</b><span>agents</span></div></div><div className="actionStatus">{actionState==="queued"?"Action queued":actionState==="error"?"Action failed":actionState?`Queuing ${actionState}…`:""}</div><nav className="worldTabs"><button className={worldTab==="overview"?"active":""} onClick={()=>setWorldTab("overview")}><Network size={13}/>Overview</button><button className={worldTab==="proof"?"active":""} onClick={()=>setWorldTab("proof")}><BadgeCheck size={13}/>Proof</button><button className={worldTab==="technology"?"active":""} onClick={()=>setWorldTab("technology")}><Zap size={13}/>Capability</button><button className={worldTab==="timeline"?"active":""} onClick={()=>setWorldTab("timeline")}><Activity size={13}/>Timeline</button></nav>{worldTab==="overview"&&<><div className="worldSection"><span className="tag">RESEARCH</span>{nodeWorld.research.agents.length?nodeWorld.research.agents.map(a=><div className="worldAgent" key={a.agent_id}><span className={"agentOrb "+a.status}><i/></span><div><b>{a.role}</b><small>{a.status.toUpperCase()} · {a.stage}</small></div></div>):<p className="worldEmpty">No active agent trajectory is attached to this object yet.</p>}</div><div className="worldSection"><span className="tag">RECENT EVIDENCE</span>{nodeWorld.research.events.length?nodeWorld.research.events.slice(0,5).map(e=><div className="worldEvent" key={e.event_id}><b>{e.event_type.replaceAll("."," · ").toUpperCase()}</b><small>{e.stage.toUpperCase()} · {new Date(e.occurred_at).toLocaleTimeString([], {hour:"2-digit",minute:"2-digit"})}</small></div>):<p className="worldEmpty">No runtime evidence linked yet.</p>}</div></>}{worldTab==="proof"&&<div className="worldSection"><span className="tag">FORMAL PROOF</span><div className="impactHero"><b>{nodeWorld.proof.verified}</b><span>verified evidence</span></div><div className="worldMeter"><i style={{width:Math.min(100,nodeWorld.proof.verified/Math.max(1,nodeWorld.proof.verified+nodeWorld.proof.failed)*100)+"%"}}/></div><p className="worldEmpty">{nodeWorld.proof.formal_status}. Failed or rejected evidence: {nodeWorld.proof.failed}.</p></div>}{worldTab==="technology"&&<div className="worldSection"><span className="tag">CAPABILITY IMPACT</span><div className="impactHero"><b>{nodeWorld.technology.best_delta===null?"—":(nodeWorld.technology.best_delta*100).toFixed(1)+"%"}</b><span>best measured delta</span></div><div className="techStats"><span><b>{nodeWorld.technology.hypotheses}</b> hypotheses</span><span><b>{nodeWorld.technology.benchmarks}</b> benchmarks</span><span><b>{nodeWorld.technology.measured_deltas}</b> measured</span></div><p className="worldEmpty">{nodeWorld.technology.status}</p></div>}{worldTab==="timeline"&&<div className="worldSection timelineSection"><span className="tag">RESEARCH PROVENANCE</span>{[...provenanceHistory.filter(x=>!x.node_id||x.node_id===nodeWorld.node.node_id),...nodeWorld.capability.map(x=>({provenance_id:"cap:"+x.snapshot_id,node_id:x.node_id,stage:"CAPABILITY",subject_id:x.benchmark_id,event_id:null,trace_id:x.trace_id,artifact_id:null,evidence_digest:null,metadata:{relative_delta:x.relative_delta},created_at:x.created_at}))].sort((a,b)=>b.created_at.localeCompare(a.created_at)).slice(0,12).map(x=><div className="timelineItem" key={x.provenance_id}><i/><div><b>{x.stage.replaceAll("_"," ")}</b><span>{x.subject_id}</span><small>{new Date(x.created_at).toLocaleString()}</small></div></div>)}{!provenanceHistory.length&&!nodeWorld.capability.length&&<p className="worldEmpty">No durable provenance has been recorded for this object yet.</p>}</div>}<div className="worldFooter"><span>{nodeWorld.node.status}</span><span>REV {nodeWorld.node.revision}</span><button onClick={()=>setQ(nodeWorld.node.label)}>Research this object <ArrowUpRight size={13}/></button></div></>:<div className="worldEmpty">Unable to load this research world.</div>}</motion.aside>}</AnimatePresence>
   </section>
  </Reveal>

  <Reveal>
   <section className="panel glass"><SectionHead eyebrow="SYSTEM STATE" title="Knowledge distribution" text="Current entity distribution across the research graph." icon={Database}/><div className="bars">{bars.map(([k,v])=><div className="barRow" key={k}><span>{k}</span><div><motion.i initial={{width:0}} whileInView={{width:Math.min(100,Math.max(4,v/data.entities.total*100*2))+"%"}} viewport={{once:true}} transition={{duration:.8,ease:[.22,1,.36,1]}}/></div><b>{v}</b></div>)}</div></section>
  </Reveal>

  <CommandPalette open={commandOpen} close={()=>setCommandOpen(false)} search={(value)=>{setQ(value);setCommandOpen(false)}} />
  <AnimatePresence>{selected&&<motion.button className="detail glass" onClick={()=>setSelected(null)} initial={{opacity:0,y:20}} animate={{opacity:1,y:0}} exit={{opacity:0,y:20}}><b>{selected.name}</b><span>{selected.entity_type} · {selected.status}</span><small>{selected.reason}</small></motion.button>}</AnimatePresence>
 </main>
}

function stablePoint(id:string,index:number){let h=0;for(let i=0;i<id.length;i++)h=(h*31+id.charCodeAt(i))>>>0;const x=8+((h+index*17)%84),y=10+(((h>>>7)+index*29)%78);return{x,y}}

function motionLabel(kind:string){const k=kind.toLowerCase();if(k.includes("verified"))return "Verification confirmed";if(k.includes("started"))return "Research trajectory started";if(k.includes("failed"))return "Research attention required";if(k.includes("queued"))return "Experiment queued";if(k.includes("claimed"))return "Worker claimed experiment";if(k.includes("accepted"))return "Evidence accepted";return "Research event";}

function CommandPalette({open,close,search}:{open:boolean;close:()=>void;search:(value:string)=>void}){
 const actions=[
  ["Search mathematics","Search the mathematical universe…","search"],
  ["Explore theorem","Find verified theorems and structures","theorem"],
  ["Start research","Open an autonomous research trajectory","research"],
  ["Verify proof","Inspect formal verification state","proof"],
  ["Run benchmark","Compare baseline and candidate capability","benchmark"],
  ["Research frontier","Explore open problems and conjectures","frontier"]
 ];
 const [value,setValue]=useState("");
 useEffect(()=>{if(open){setValue("");requestAnimationFrame(()=>document.getElementById("laap-command-input")?.focus())}},[open]);
 if(!open)return null;
 const filtered=actions.filter(a=>(a[0]+" "+a[1]).toLowerCase().includes(value.toLowerCase()));
 return <AnimatePresence><motion.div className="commandBackdrop" initial={{opacity:0}} animate={{opacity:1}} exit={{opacity:0}} onMouseDown={close}><motion.div className="commandPalette glass" initial={{opacity:0,y:-18,scale:.98}} animate={{opacity:1,y:0,scale:1}} exit={{opacity:0,y:-12,scale:.98}} onMouseDown={e=>e.stopPropagation()}><div className="commandInput"><Search size={17}/><input id="laap-command-input" value={value} onChange={e=>setValue(e.target.value)} placeholder="Search, explore, research…" /><kbd>ESC</kbd></div><div className="commandList">{filtered.map(a=><button key={a[0]} onClick={()=>search(a[2])}><span><b>{a[0]}</b><small>{a[1]}</small></span><ArrowUpRight size={15}/></button>)}</div><div className="commandFooter"><span>LAAP COMMAND</span><span>Mathematics · Research · Agents · Runtime</span></div></motion.div></motion.div></AnimatePresence>
}

function Reveal({children,delay=0,wide=false}:{children:React.ReactNode;delay?:number;wide?:boolean}){return <motion.div className={wide?"reveal wideReveal":"reveal"} variants={reveal} initial="hidden" whileInView="show" viewport={{once:true,amount:.12}} transition={{delay}}>{children}</motion.div>}

function MissionCard({n,icon:Icon,eyebrow,title,body,children}:{n:string;icon:LucideIcon;eyebrow:string;title:string;body:string;children?:React.ReactNode}){return <article className="mission-card glass"><span className="mission-index"><Icon size={14}/>{n}</span><p className="eyebrow">{eyebrow}</p><h2>{title}</h2><p>{body}</p>{children}</article>}

function VisualCard({label,title,desc,icon:Icon,visual,onExplore}:{label:string;title:string;desc:string;icon:LucideIcon;visual:string;onExplore:()=>void}){return <motion.article className="card glass iconCard" whileHover={{y:-6}} transition={spring}><div className="cardVisual"><img src={visual} alt="" loading="lazy"/><div className="cardVisualShade"/></div><div className="moduleIcon"><Icon size={20}/></div><div className="tag">{label}</div><h2>{title}</h2><p>{desc}</p><button className="textButton" onClick={onExplore}>Explore <ArrowUpRight size={15}/></button></motion.article>}

function SectionHead({eyebrow,title,text,icon:Icon,pill}:{eyebrow:string;title:string;text:string;icon:LucideIcon;pill?:string}){return <div className="sectionHead"><div><p className="eyebrow"><Icon size={13}/>{eyebrow}</p><h2>{title}</h2><p>{text}</p></div>{pill&&<span className="pill"><Activity size={13}/>{pill}</span>}</div>}

function Metric({label,value}:{label:string;value:number|string}){return <div className="metric glass"><span>{label}</span><strong>{typeof value==="number"?value.toLocaleString():value}</strong></div>}

function LaapMark({mini=false}:{mini?:boolean}){
 return <svg className={mini?"laap-mark mini":"laap-mark"} viewBox="0 0 800 260" role={mini?"img":undefined} aria-label={mini?"LAAP logo":undefined}>
  <defs><linearGradient id="laapChrome" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#fff"/><stop offset=".42" stopColor="#cbd5df"/><stop offset=".68" stopColor="#fff"/><stop offset="1" stopColor="#7d8a96"/></linearGradient><linearGradient id="laapEdge" x1="0" y1="0" x2="1" y2="0"><stop stopColor="#79ddff"/><stop offset=".5" stopColor="#fff"/><stop offset="1" stopColor="#4ca7d4"/></linearGradient><filter id="laapShadow"><feDropShadow dx="0" dy="14" stdDeviation="12" floodColor="#000" floodOpacity=".7"/></filter></defs>
  <g transform="translate(0 8)" opacity=".75" filter="url(#laapShadow)"><path className="logo-extrude" d="M42 42H112V184H214L238 218H42Q24 218 24 200V60Q24 42 42 42ZM210 218L319 42H381L491 218H414L385 169H285L256 218ZM438 218L542 42H604L706 218H629L603 169H509L482 218ZM592 42H744Q774 42 774 72V132Q774 162 744 162H652V218H592V42ZM652 91V114H715V91Z"/></g>
  <g><path className="logo-face" d="M42 32H112V174H214L238 208H42Q24 208 24 190V50Q24 32 42 32ZM210 208L319 32H381L491 208H414L385 159H285L256 208ZM438 208L542 32H604L706 208H629L603 159H509L482 208ZM592 32H744Q774 32 774 62V122Q774 152 744 152H652V208H592V32ZM652 81V104H715V81Z" fill="url(#laapChrome)" stroke="url(#laapEdge)" strokeWidth="5" strokeLinejoin="round"/><path d="M42 43H102V165H228M293 150H377M521 150H596M607 43H744Q761 43 761 62V121Q761 139 744 139H652" fill="none" stroke="rgba(255,255,255,.78)" strokeWidth="4" strokeLinecap="round"/><path d="M42 198H240M278 198L319 143M452 198L542 43M604 198H640" fill="none" stroke="#5cd6ff" strokeWidth="4" strokeLinecap="round" opacity=".75"/><g className="logo-tech"><circle cx="246" cy="190" r="5"/><circle cx="522" cy="190" r="5"/><circle cx="768" cy="122" r="4"/><circle cx="318" cy="30" r="5"/></g></g>
 </svg>
}
