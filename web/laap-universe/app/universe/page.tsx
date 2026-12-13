"use client";
import "./universe.css";
import {useEffect,useMemo,useState} from "react";
import {Network,Activity,Search,Command,ShieldCheck} from "lucide-react";
import UniverseGraph from "../../components/UniverseGraph";
import UniverseGraph2D from "../../components/UniverseGraph2D";
import NodeInspector from "../../components/NodeInspector";
import UniverseNavigator,{ViewMode,TrustLegend} from "../../components/UniverseNavigator";
import {laapApi,MathNode,MathEdge,Evidence} from "../../lib/api";
const demoNodes:MathNode[]=[{id:"demo:rh",label:"Riemann Hypothesis",kind:"CONJECTURE",status:"OPEN",domain:"Analytic Number Theory",score:.94},{id:"demo:pnt",label:"Prime Number Theorem",kind:"THEOREM",status:"VERIFIED",domain:"Number Theory",score:.88},{id:"demo:fourier",label:"Fourier inversion lemma",kind:"LEMMA",status:"VERIFIED",domain:"Harmonic Analysis",score:.81},{id:"demo:ns",label:"Navier–Stokes",kind:"PROBLEM",status:"OPEN",domain:"PDE",score:.79},{id:"demo:lean",label:"Lean proof artifact",kind:"PROOF",status:"VERIFIED",domain:"Formal Mathematics",score:.76},{id:"demo:gap",label:"Generalized zero-free region",kind:"CONJECTURE",status:"PARTIAL",domain:"Analytic Number Theory",score:.73}];
const demoEdges:MathEdge[]=[{source:"demo:pnt",target:"demo:fourier",kind:"DEPENDS_ON"},{source:"demo:rh",target:"demo:pnt",kind:"RELATED_TO"},{source:"demo:ns",target:"demo:fourier",kind:"USES"},{source:"demo:lean",target:"demo:pnt",kind:"PROVES"},{source:"demo:gap",target:"demo:rh",kind:"GENERALIZES"}];
export default function UniversePage(){
 const [nodes,setNodes]=useState(demoNodes),[edges,setEdges]=useState(demoEdges),[selected,setSelected]=useState<MathNode|null>(null),[evidence,setEvidence]=useState<Evidence[]>([]),[mode,setMode]=useState<"3D"|"2D">("3D"),[live,setLive]=useState(false);
 useEffect(()=>{const center=process.env.NEXT_PUBLIC_LAAP_UNIVERSE_CENTER;if(!center)return;laapApi.mugTile(center,2,500).then(x=>{setNodes(x.nodes);setEdges(x.edges);setLive(true)}).catch(()=>{})},[]);
 useEffect(()=>{if(!selected)return;const loader=selected.kind==="THEOREM"||selected.kind==="PROOF"?laapApi.proofContext:selected.kind==="CONJECTURE"?laapApi.conjecture:laapApi.world;loader(selected.id).then(x=>setEvidence(x.evidence)).catch(()=>setEvidence([]))},[selected]);
 const verified=useMemo(()=>nodes.filter(n=>n.status==="VERIFIED").length,[nodes]);
 return <main className="universe-page">
  <header className="universe-toolbar glass"><div><span className="kicker">MUG / RESEARCH OS</span><h1>Mathematical Universe</h1></div><div className="toolbar-stats"><span><Network size={12}/>{nodes.length} nodes</span><span><Activity size={12}/>{verified} verified</span></div></header>
  <UniverseNavigator nodes={nodes} onSelect={setSelected}/><ViewMode mode={mode} setMode={setMode}/><TrustLegend/>
  <section className="universe-stage">{mode==="3D"?<UniverseGraph nodes={nodes} edges={edges} onSelect={setSelected}/>:<UniverseGraph2D nodes={nodes} edges={edges} onSelect={setSelected}/>}<div className="live-badge"><i/> {live?"LIVE MUG":"DEMO GRAPH"}</div>{selected&&<NodeInspector node={selected} evidence={evidence} onClose={()=>setSelected(null)}/>}</section>
  <footer className="universe-footer glass"><span>Mathematical Universe · {nodes.length} nodes · {edges.length} relations</span><span><ShieldCheck size={11}/> Verification Firewall active</span></footer>
 </main>
}
