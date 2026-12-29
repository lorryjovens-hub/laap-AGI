"use client";
import "./universe.css";
import {useCallback,useEffect,useState} from "react";
import {Search,SlidersHorizontal,Layers3,Command,Network,Activity} from "lucide-react";
import UniverseGraph from "../../components/UniverseGraph";
import UniverseGraph2D from "../../components/UniverseGraph2D";
import UniverseNavigator,{ViewMode,TrustLegend} from "../../components/UniverseNavigator";
import NodeInspector from "../../components/NodeInspector";
import CommandPalette from "../../components/CommandPalette";
import ResearchStatus from "../../components/ResearchStatus";
import {laapApi,MathNode,MathEdge,Evidence} from "../../lib/api";

const demoNodes:MathNode[]=[
{id:"demo:theorem:riemann",label:"Riemann Hypothesis",kind:"CONJECTURE",status:"OPEN",domain:"Analytic Number Theory",score:.94},
{id:"demo:theorem:prime",label:"Prime Number Theorem",kind:"THEOREM",status:"VERIFIED",domain:"Number Theory",score:.88},
{id:"demo:lemma:fourier",label:"Fourier inversion lemma",kind:"LEMMA",status:"VERIFIED",domain:"Harmonic Analysis",score:.81},
{id:"demo:problem:navier",label:"Navier–Stokes",kind:"PROBLEM",status:"OPEN",domain:"PDE",score:.79},
{id:"demo:proof:formal",label:"Lean proof artifact",kind:"PROOF",status:"VERIFIED",domain:"Formal Mathematics",score:.76}];
const demoEdges:MathEdge[]=[
{source:demoNodes[1].id,target:demoNodes[2].id,kind:"DEPENDS_ON"},
{source:demoNodes[0].id,target:demoNodes[1].id,kind:"RELATED_TO"},
{source:demoNodes[3].id,target:demoNodes[2].id,kind:"USES"},
{source:demoNodes[4].id,target:demoNodes[1].id,kind:"PROVES"}];

export default function UniversePage(){
 const [nodes,setNodes]=useState(demoNodes),[edges,setEdges]=useState(demoEdges),[selected,setSelected]=useState<MathNode|null>(null),[evidence,setEvidence]=useState<Evidence[]>([]),[query,setQuery]=useState(""),[live,setLive]=useState(false),[mode,setMode]=useState<"3D"|"2D">("3D"),[loading,setLoading]=useState(false),[error,setError]=useState<string|null>(null);
 const loadUniverse=useCallback(()=>{const center=process.env.NEXT_PUBLIC_LAAP_UNIVERSE_CENTER;if(!center){setLive(false);return}setLoading(true);setError(null);laapApi.mugTile(center,2,240).then(x=>{setNodes(x.nodes);setEdges(x.edges);setLive(true)}).catch(e=>{setLive(false);setError(e instanceof Error?e.message:"MUG API unavailable")}).finally(()=>setLoading(false))},[]);
 useEffect(()=>{loadUniverse()},[loadUniverse]);
 useEffect(()=>{if(!selected)return;const id=selected.id;const load=selected.kind==="THEOREM"||selected.kind==="PROOF"?laapApi.proofContext(id):selected.kind==="CONJECTURE"?laapApi.conjecture(id):laapApi.world(id);load.then(x=>setEvidence(x.evidence)).catch(()=>setEvidence([]))},[selected]);
 const filtered=nodes.filter(n=>!query||n.label.toLowerCase().includes(query.toLowerCase())||n.domain?.toLowerCase().includes(query.toLowerCase()));
 const verified=nodes.filter(n=>n.status==="VERIFIED").length;
 const toggleMode=useCallback(()=>setMode(m=>m==="3D"?"2D":"3D"),[]);
 return <main className="universe-page">
  <header className="universe-toolbar glass"><div><span className="kicker">MUG / RESEARCH OS</span><h1>Mathematical Universe</h1></div><div className="universe-search"><Search size={14}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Filter loaded graph…"/><kbd><Command size={11}/> K</kbd></div><div className="toolbar-actions"><button onClick={toggleMode}><Layers3 size={15}/> {mode}</button><button onClick={()=>document.querySelector<HTMLInputElement>(".navigator-search input")?.focus()}><SlidersHorizontal size={15}/> Filters</button></div></header>
  <div className="toolbar-stats glass"><span><Network size={12}/>{nodes.length} nodes</span><span><Activity size={12}/>{verified} verified</span></div>
  <UniverseNavigator nodes={nodes} onSelect={setSelected}/>
  <ViewMode mode={mode} setMode={setMode}/><TrustLegend/>
  <section className="universe-stage">{mode==="3D"?<UniverseGraph nodes={filtered} edges={edges} onSelect={setSelected}/>:<UniverseGraph2D nodes={filtered} edges={edges} onSelect={setSelected}/>}<div className="live-badge"><i/> {live?"LIVE MUG":"DEMO GRAPH"}</div><ResearchStatus loading={loading} error={error} onRetry={loadUniverse}/>{selected&&<NodeInspector node={selected} evidence={evidence} onClose={()=>setSelected(null)}/>}</section>
  <footer className="universe-footer glass"><span>{filtered.length} nodes · {edges.length} edges</span><span>Context is navigational; only independently verified evidence establishes mathematical truth.</span></footer>
  <CommandPalette onSelect={setSelected} onToggleMode={toggleMode}/>
 </main>
}