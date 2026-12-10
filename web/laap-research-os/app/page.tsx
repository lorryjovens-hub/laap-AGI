"use client";
import {useEffect,useMemo,useState} from "react";
type Dashboard={entities:{total:number;by_type:Record<string,number>;by_status:Record<string,number>};edges:number;memory_items:number};
type Hit={entity_id:string;name:string;entity_type:string;status:string;score:number;reason:string;channels:string[]};
type Theorem={declaration_id:string;name:string;statement:string;score:number;proof_status:string;dependencies:number};
type Paper={id:string;title:string;abstract:string;authors:string[];year:number|null;venue:string|null;source:string};
const fallback:Dashboard={entities:{total:1248,by_type:{theorem:382,object:214,structure:176,problem:91},by_status:{verified:612,open:304,proposed:227,disproved:105}},edges:3842,memory_items:486};
const modules=[["UNIVERSE","Mathematical Universe","Canonical objects, structures and relations."],["FRONTIER","Research Frontier","Open problems, conjectures and research gaps."],["RESEARCH","Research Lab","Retrieval-grounded research trajectories."],["PROOF","Lean Proof Studio","Formal declarations and kernel verification."],["MEMORY","Research Memory","Hypotheses, failures, insights and proof attempts."]];
export default function Home(){
 const [data,setData]=useState<Dashboard>(fallback),[q,setQ]=useState(""),[hits,setHits]=useState<Hit[]>([]);
 const [theorems,setTheorems]=useState<Theorem[]>([]),[papers,setPapers]=useState<Paper[]>([]),[mode,setMode]=useState("universe");
 const [selected,setSelected]=useState<Hit|null>(null),[backend,setBackend]=useState(false);
 useEffect(()=>{fetch("/api/v1/dashboard").then(r=>r.ok?r.json():null).then(x=>{if(x){setData(x);setBackend(true)}}).catch(()=>{});},[]);
 async function search(e?:React.FormEvent){e?.preventDefault();if(!q.trim())return;const r=await fetch("/api/v1/search?q="+encodeURIComponent(q)+"&limit=10");if(r.ok)setHits((await r.json()).hits||[]);}
 async function specialist(kind:"theorems"|"literature"){if(!q.trim())return;const r=await fetch("/api/v1/"+kind+"?q="+encodeURIComponent(q)+"&limit=8");if(!r.ok)return;const x=await r.json();kind==="theorems"?setTheorems(x.hits||[]):setPapers(x.hits||[]);}
 const bars=useMemo(()=>Object.entries(data.entities.by_type).slice(0,6),[data]);
 return <main className="shell">
  <header className="topbar"><div><strong>LAAP</strong><span>Mathematical Research OS · V0.6</span></div><div className="status"><i className={backend?"live":""}/>{backend?"research substrate online":"demo fallback"}</div></header>
  <section className="hero"><p className="eyebrow">MATHEMATICAL RAG · RESEARCH COCKPIT</p><h1>Search the mathematical universe.<br/>Then research from evidence.</h1><p className="lead">Hybrid retrieval connects canonical entities, graph neighborhoods, formal theorems and literature without collapsing hypotheses into verified mathematics.</p>
   <form className="search" onSubmit={search}><span>⌕</span><input value={q} onChange={e=>setQ(e.target.value)} placeholder="Try: prime number theorem, elliptic curve, topology…" aria-label="Search mathematics"/><button>Search</button></form>
   <div className="modes">{["universe","theorems","literature"].map(m=><button className={mode===m?"active":""} key={m} onClick={()=>{setMode(m);if(m==="theorems")specialist("theorems");if(m==="literature")specialist("literature")}}>{m}</button>)}</div>
  </section>
  {mode==="universe"&&<section className="results">{hits.length?hits.map(h=><button key={h.entity_id} onClick={()=>setSelected(h)}><div><b>{h.name}</b><span>{h.entity_type} · {h.status}</span></div><small>{h.channels.join(" + ")} · {h.score.toFixed(3)}</small></button>):<div className="empty">Run a query to retrieve canonical mathematics and graph-neighborhood evidence.</div>}</section>}
  {mode==="theorems"&&<section className="results">{theorems.length?theorems.map(t=><div className="resultRow" key={t.declaration_id}><div><b>{t.name}</b><span>{t.proof_status} · {t.dependencies} deps</span></div><small>{t.statement}</small></div>):<div className="empty">Search for a theorem or concept.</div>}</section>}
  {mode==="literature"&&<section className="results">{papers.length?papers.map(p=><div className="resultRow" key={p.id}><div><b>{p.title}</b><span>{p.year??"n.d."} · {p.source}</span></div><small>{p.abstract||"No abstract indexed."}</small></div>):<div className="empty">Search the federated literature index.</div>}</section>}
  <section className="metrics"><Metric label="Canonical entities" value={data.entities.total}/><Metric label="Graph relations" value={data.edges}/><Metric label="Research memory" value={data.memory_items}/><Metric label="Verified" value={data.entities.by_status?.verified||data.entities.by_status?.VERIFIED||0}/></section>
  <section className="grid">{modules.map(([label,title,desc])=><article key={label} className="card"><div className="tag">{label}</div><h2>{title}</h2><p>{desc}</p><button onClick={()=>{setQ(title.replace("Mathematical ",""));setMode("universe")}}>Explore →</button></article>)}</section>
  <section className="universe"><div className="sectionHead"><div><p className="eyebrow">LIVE OBSERVABILITY</p><h2>Mathematical Universe</h2><p>Retrieval substrate · canonical graph · derived indexes</p></div><span className="pill">{data.entities.total.toLocaleString()} entities</span></div>
   <div className="viz"><div className="orbit o1"/><div className="orbit o2"/><div className="core">RESEARCH<br/>GRAPH</div>{["Number Theory","Algebra","Analysis","Topology","Geometry","Logic"].map((n,i)=><button key={n} className={"node p"+i} onClick={()=>{setQ(n);setMode("universe")}}>{n}</button>)}</div>
  </section>
  <section className="panel"><div><p className="eyebrow">INDEX STATE</p><h2>Knowledge distribution</h2></div><div className="bars">{bars.map(([k,v])=><div className="barRow" key={k}><span>{k}</span><div><i style={{width:Math.min(100,Math.max(4,v/data.entities.total*100*2))+"%"}}/></div><b>{v}</b></div>)}</div></section>
  {selected&&<button className="detail" onClick={()=>setSelected(null)}><b>{selected.name}</b><span>{selected.entity_type} · {selected.status}</span><small>{selected.reason}</small><small>Channels: {selected.channels.join(" → ")}</small></button>}
 </main>
}
function Metric({label,value}:{label:string;value:number}){return <div className="metric"><span>{label}</span><strong>{value.toLocaleString()}</strong></div>}
