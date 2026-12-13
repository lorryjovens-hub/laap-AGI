"use client";
import type {MathNode,MathEdge} from "../lib/api";
export default function UniverseGraph2D({nodes,edges,onSelect}:{nodes:MathNode[];edges:MathEdge[];onSelect:(n:MathNode)=>void}){
 const pos=new Map(nodes.map((n,i)=>[n.id,{x:50+40*Math.cos(i*2.4)*Math.sqrt((i+1)/Math.max(nodes.length,1)),y:50+36*Math.sin(i*2.4)*Math.sqrt((i+1)/Math.max(nodes.length,1))}]));
 return <svg className="graph-2d" viewBox="0 0 100 100" preserveAspectRatio="xMidYMid slice">
  <defs><filter id="glow"><feGaussianBlur stdDeviation=".35" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
  {edges.slice(0,700).map((e,i)=>{const a=pos.get(e.source),b=pos.get(e.target);return a&&b?<line key={i} x1={a.x} y1={a.y} x2={b.x} y2={b.y} className="graph-edge"/>:null})}
  {nodes.map(n=>{const p=pos.get(n.id)!;return <g key={n.id} transform={`translate(${p.x} ${p.y})`} className="graph-node-2d" onClick={()=>onSelect(n)}><circle r={n.status==="VERIFIED"?1.35:.9} className={n.status==="DISPROVED"?"node-disproved":n.status==="VERIFIED"?"node-verified":"node-open"}/><title>{n.label}</title></g>})}
 </svg>
}
