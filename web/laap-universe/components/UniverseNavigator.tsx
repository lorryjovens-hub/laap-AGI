"use client";
import {useMemo,useState} from "react";
import {Search,SlidersHorizontal,Maximize2,Box,GitBranch,ShieldCheck} from "lucide-react";
import type {MathNode} from "../lib/api";
export default function UniverseNavigator({nodes,onSelect}:{nodes:MathNode[];onSelect:(n:MathNode)=>void}){
 const [q,setQ]=useState(""),[kind,setKind]=useState("ALL"),[status,setStatus]=useState("ALL");
 const kinds=useMemo(()=>["ALL",...Array.from(new Set(nodes.map(n=>n.kind))).sort()],[nodes]);
 const results=nodes.filter(n=>(kind==="ALL"||n.kind===kind)&&(status==="ALL"||n.status===status)&&(!q||n.label.toLowerCase().includes(q.toLowerCase())||n.id.toLowerCase().includes(q.toLowerCase())||n.domain?.toLowerCase().includes(q.toLowerCase()))).slice(0,12);
 return <div className="navigator glass">
  <div className="navigator-search"><Search size={14}/><input value={q} onChange={e=>setQ(e.target.value)} placeholder="Search the mathematical universe…"/><kbd>⌘K</kbd></div>
  <div className="filter-row"><SlidersHorizontal size={12}/><select value={kind} onChange={e=>setKind(e.target.value)}>{kinds.map(k=><option key={k}>{k}</option>)}</select><select value={status} onChange={e=>setStatus(e.target.value)}><option>ALL</option><option>OPEN</option><option>VERIFIED</option><option>DISPROVED</option><option>PARTIAL</option></select></div>
  {q&&<div className="search-results">{results.length?results.map(n=><button key={n.id} onClick={()=>onSelect(n)}><span className="result-kind">{n.kind}</span><span><strong>{n.label}</strong><small>{n.domain??"Unknown domain"}</small></span></button>):<div className="no-results">No mathematical object found.</div>}</div>}
 </div>
}
export function ViewMode({mode,setMode}:{mode:"3D"|"2D";setMode:(m:"3D"|"2D")=>void}){return <div className="view-mode glass"><button className={mode==="3D"?"active":""} onClick={()=>setMode("3D")}><Box size={13}/>3D</button><button className={mode==="2D"?"active":""} onClick={()=>setMode("2D")}><GitBranch size={13}/>2D</button></div>}
export function TrustLegend(){return <div className="trust-legend glass"><span><i className="verified-dot"/><ShieldCheck size={11}/> VERIFIED</span><span><i className="open-dot"/> OPEN</span><span><i className="disproved-dot"/> DISPROVED</span></div>}
