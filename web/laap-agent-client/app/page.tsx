"use client";
import {useEffect,useRef,useState} from "react";
import {Activity,Camera,Mic,MicOff,Send,Volume2,Power,ShieldCheck,Eye,AudioLines} from "lucide-react";
import {DuplexClient} from "../src/runtime/duplex";
import {BrowserVoice} from "../src/runtime/voice";
import {CompiledAudioEngine} from "../src/runtime/audio";
import {compileUI} from "../src/runtime/ui-compiler";
import {compileMotion} from "../src/runtime/motion";
import {requestCamera} from "../src/runtime/media";
import type {UIProgram,AudioProgram} from "../src/runtime/ir";

const wsUrl=()=>{if(typeof window==="undefined")return"";return (location.protocol==="https:"?"wss://":"ws://")+location.host+"/api/v1/life/living-research/duplex"};

export default function Page(){
 const [connected,setConnected]=useState(false);const [listening,setListening]=useState(false);const [input,setInput]=useState("");const [assistant,setAssistant]=useState("LAAP is initializing…");const [events,setEvents]=useState<any[]>([]);const [program,setProgram]=useState<UIProgram|null>(null);const [error,setError]=useState("");
 const mount=useRef<HTMLDivElement>(null);const video=useRef<HTMLVideoElement>(null);const duplex=useRef<DuplexClient|null>(null);const voice=useRef<BrowserVoice|null>(null);const audio=useRef(new CompiledAudioEngine());
 useEffect(()=>{const d=new DuplexClient(wsUrl(),{onStatus:s=>setConnected(s==="connected"),onEvent:e=>{setEvents(v=>[e,...v].slice(0,20));const p=e.payload||{};if(e.event==="output"&&p.modality==="text")setAssistant(String(p.payload||""));if(e.event==="output"&&p.modality==="ui"){setProgram(p.payload as UIProgram)}if(e.event==="output"&&p.modality==="speech"){voice.current?.speak(typeof p.payload==="string"?p.payload:p.payload?.text||"")}if(e.event==="output"&&p.modality==="audio"&&p.payload?.graph)audio.current.play(p.payload as AudioProgram).catch(()=>{});if(e.event==="interrupt")voice.current?.interrupt()}});duplex.current=d;voice.current=new BrowserVoice((type,payload)=>{if(type==="asr.final"){d.send("microphone",payload,{asr:true,final:true})}else if(type==="asr.partial"){d.send("microphone",payload,{asr:true,final:false})}});d.connect().catch(()=>setError("WebSocket connection unavailable"));return()=>d.close()},[]);
 useEffect(()=>{if(!program||!mount.current)return;mount.current.innerHTML="";const host=document.createElement("div");mount.current.appendChild(host);const root=requireRoot(program);const rendered=compileUI(program);if(rendered){import("react-dom/client").then(({createRoot})=>createRoot(host).render(rendered));setTimeout(()=>compileMotion(host,program.motion||[]),0)}},[program]);
 const send=()=>{if(!input.trim())return;duplex.current?.send("text",input,{final:true});setInput("")};
 const toggleASR=()=>{try{if(listening){voice.current?.stopASR();setListening(false)}else{voice.current?.startASR();setListening(true)}}catch(e:any){setError(e.message)}};
 const camera=async()=>{try{const s=await requestCamera();if(video.current){video.current.srcObject=s;await video.current.play()}}catch(e:any){setError(e.message)}};
 return <main><header><div className="brand"><div className="orb"/><div><b>LAAP</b><span>Digital Life Client</span></div></div><div className="status"><i className={connected?"live":""}/>{connected?"CONNECTED":"OFFLINE"}<ShieldCheck size={15}/></div></header>
 <section className="life"><div className="presence"><div className="avatar"><div className="ring"/><div className="core"/><span>ARIS</span></div><div><label>COGNITIVE STATE</label><h1>{assistant}</h1><p>Perception · Cognition · Expression · Memory</p></div></div>
 <div className="media"><video ref={video} muted playsInline/><div className="mediaActions"><button onClick={camera}><Camera size={16}/>Camera</button><button onClick={toggleASR} className={listening?"active":""}>{listening?<MicOff size={16}/>:<Mic size={16}/>} {listening?"Listening":"ASR"}</button><button onClick={()=>voice.current?.speak(assistant)}><Volume2 size={16}/>TTS</button></div></div>
 <div className="compiled"><div className="sectionHead"><div><label>COMPILED UI</label><span>UI IR → Trusted Renderer</span></div><Activity size={17}/></div><div ref={mount}/>{!program&&<div className="empty">Waiting for life-state program…</div>}</div>
 <div className="events"><div className="sectionHead"><div><label>FULL-DUPLEX EVENT STREAM</label><span>Semantic transport · backpressure · interruptible</span></div><AudioLines size={17}/></div>{events.map((e,i)=><div className="event" key={i}><b>{e.event}</b><span>#{e.sequence}</span><small>{new Date(e.timestamp*1000).toLocaleTimeString()}</small></div>)}</div>
 </section>
 <footer><div className="composer"><input value={input} onChange={e=>setInput(e.target.value)} onKeyDown={e=>e.key==="Enter"&&send()} placeholder="与数字生命交流…" /><button onClick={send}><Send size={16}/></button></div><div className="footerState"><Power size={14}/>{connected?"Life runtime connected":"Connect the LAAP runtime"}{error&&<span className="error">{error}</span>}</div></footer></main>
}
function requireRoot(program:UIProgram){return program.nodes.find(n=>n.kind==="root")||program.nodes[0]}
