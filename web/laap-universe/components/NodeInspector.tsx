"use client";
import {X,ShieldCheck,FlaskConical,Network} from "lucide-react";
import type {MathNode,Evidence} from "../lib/api";

export default function NodeInspector({node,evidence=[],onClose}:{node:MathNode|null;evidence?:Evidence[];onClose:()=>void}) {
  if(!node)return null;
  const verified=evidence.some(e=>e.verified&&e.trust==="VERIFIED");
  return <aside className="inspector glass">
    <div className="inspector-head"><div><span className="kicker">NODE INSPECTOR</span><h2>{node.label}</h2></div><button onClick={onClose}><X size={16}/></button></div>
    <div className="node-meta"><span>{node.kind}</span><span>{node.status??"UNKNOWN"}</span>{node.domain&&<span>{node.domain}</span>}</div>
    <div className={`trust-badge ${verified?"verified":""}`}><ShieldCheck size={15}/><div><strong>{verified?"KERNEL / VERIFIED EVIDENCE":"EVIDENCE NOT VERIFIED"}</strong><small>{verified?"Independent verification evidence attached":"Context and research evidence only"}</small></div></div>
    <div className="inspector-section"><span className="kicker">CANONICAL ID</span><code>{node.id}</code></div>
    <div className="inspector-section"><span className="kicker">EVIDENCE</span>{evidence.length ? <div className="evidence-list">{evidence.map(e=><div key={e.id}><Network size={13}/><span>{e.kind}</span><small>{e.trust}</small></div>)}</div> : <div className="empty"><FlaskConical size={14}/>No evidence attached</div>}</div>
    <button className="inspector-action">Open research context →</button>
  </aside>;
}
