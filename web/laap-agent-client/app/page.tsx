"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity, AudioLines, Camera, CameraOff, Check, ChevronRight, CircleDot,
  Eye, Hand, Layers3, Mic, MicOff, Orbit, Pause, Play, Radio, Send,
  ShieldCheck, Sparkles, Volume2, Waves, X,
} from "lucide-react";
import { DuplexClient } from "../src/runtime/duplex";
import { BrowserVoice } from "../src/runtime/voice";
import { CompiledAudioEngine } from "../src/runtime/audio";
import { compileUI } from "../src/runtime/ui-compiler";
import { compileMotion } from "../src/runtime/motion";
import { requestCamera } from "../src/runtime/media";
import { startGestureRecognition, type GestureFrame } from "../src/runtime/gesture";
import type { UIProgram, AudioProgram } from "../src/runtime/ir";

type VizMode = "overview" | "perception" | "world" | "trajectory";
const MODES: VizMode[] = ["overview", "perception", "world", "trajectory"];
const MODE_LABELS: Record<VizMode, string> = {
  overview: "总览", perception: "多模态感知", world: "世界状态", trajectory: "认知轨迹",
};
const wsUrl = () => {
  if (typeof window === "undefined") return "";
  const configured = process.env.NEXT_PUBLIC_LAAP_WS_URL;
  if (configured) return configured;
  const protocol = location.protocol === "https:" ? "wss://" : "ws://";
  return protocol + location.hostname + ":11530/v1/duplex";
};

export default function Page() {
  const [connected, setConnected] = useState(false);
  const [listening, setListening] = useState(false);
  const [cameraOn, setCameraOn] = useState(false);
  const [gestureOn, setGestureOn] = useState(false);
  const [gesture, setGesture] = useState<GestureFrame | null>(null);
  const [gestureStatus, setGestureStatus] = useState("手势引擎待机");
  const [input, setInput] = useState("");
  const [assistant, setAssistant] = useState("等待认知信号接入");
  const [events, setEvents] = useState<any[]>([]);
  const [program, setProgram] = useState<UIProgram | null>(null);
  const [error, setError] = useState("");
  const [mode, setMode] = useState<VizMode>("overview");
  const [hud, setHud] = useState(true);
  const [stream, setStream] = useState<MediaStream | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [lastGesture, setLastGesture] = useState("—");
  const mount = useRef<HTMLDivElement>(null);
  const video = useRef<HTMLVideoElement>(null);
  const overlay = useRef<HTMLCanvasElement>(null);
  const duplex = useRef<DuplexClient | null>(null);
  const voice = useRef<BrowserVoice | null>(null);
  const audio = useRef(new CompiledAudioEngine());
  const gestureStop = useRef<(() => void) | null>(null);

  useEffect(() => {
    const d = new DuplexClient(wsUrl(), {
      onStatus: s => setConnected(s === "connected"),
      onEvent: e => {
        setEvents(v => [e, ...v].slice(0, 32));
        const p = e.payload || {};
        if (e.event === "output" && p.modality === "text") setAssistant(String(p.payload || ""));
        if (e.event === "output" && p.modality === "ui") setProgram(p.payload as UIProgram);
        if (e.event === "output" && p.modality === "speech") voice.current?.speak(typeof p.payload === "string" ? p.payload : p.payload?.text || "");
        if (e.event === "output" && p.modality === "audio" && p.payload?.graph) audio.current.play(p.payload as AudioProgram).catch(() => {});
        if (e.event === "interrupt") voice.current?.interrupt();
      },
    });
    duplex.current = d;
    voice.current = new BrowserVoice((type, payload) => {
      if (type === "asr.final") d.send("microphone", payload, { asr: true, final: true });
      else if (type === "asr.partial") d.send("microphone", payload, { asr: true, final: false });
    });
    d.connect().catch(() => setError("WebSocket 连接不可用；本地视觉交互仍可使用"));
    return () => { gestureStop.current?.(); d.close(); streamRef.current?.getTracks().forEach(t => t.stop()); };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!program || !mount.current) return;
    mount.current.innerHTML = "";
    const host = document.createElement("div");
    mount.current.appendChild(host);
    const rendered = compileUI(program);
    if (rendered) import("react-dom/client").then(({ createRoot }) => {
      if (!host.isConnected) return;
      const root = createRoot(host);
      root.render(rendered);
      window.setTimeout(() => compileMotion(host, program.motion || []), 0);
    });
  }, [program]);

  const send = useCallback(() => {
    if (!input.trim()) return;
    const accepted = duplex.current?.send("text", input.trim(), { final: true });
    if (!accepted) {
      setError("实时链路未就绪或发送缓冲区已满，请稍后重试");
      return;
    }
    setInput("");
  }, [input]);

  const startCamera = async () => {
    try {
      const s = await requestCamera();
      setStream(s);
      streamRef.current = s;
      if (video.current) { video.current.srcObject = s; await video.current.play(); }
      setCameraOn(true);
      setError("");
    } catch (e) { setError(e instanceof Error ? e.message : "无法访问摄像头"); }
  };

  const stopCamera = () => {
    gestureStop.current?.(); gestureStop.current = null;
    stream?.getTracks().forEach(t => t.stop());
    setStream(null); streamRef.current = null; setCameraOn(false); setGestureOn(false); setGesture(null);
    if (video.current) video.current.srcObject = null;
    const ctx = overlay.current?.getContext("2d");
    if (ctx && overlay.current) ctx.clearRect(0, 0, overlay.current.width, overlay.current.height);
    setGestureStatus("手势引擎待机");
  };

  const enableGestures = async () => {
    if (!cameraOn) { await startCamera(); }
    const activeVideo = video.current;
    if (!activeVideo) return;
    try {
      setGestureStatus("正在加载 Google MediaPipe 模型…");
      gestureStop.current?.();
      gestureStop.current = await startGestureRecognition(activeVideo, frame => {
        setGesture(frame);
        if (frame.acceptedGesture) {
          setLastGesture(frame.acceptedGesture);
          if (frame.acceptedGesture === "Open_Palm") setHud(v => !v);
          if (frame.acceptedGesture === "Victory") setMode(v => MODES[(MODES.indexOf(v) + 1) % MODES.length]);
          if (frame.acceptedGesture === "Pointing_Up") setMode(v => MODES[(MODES.indexOf(v) + 1) % MODES.length]);
        }
        drawLandmarks(overlay.current, frame.landmarks);
      }, message => setGestureStatus(message));
      setGestureOn(true);
      setGestureStatus("手势识别运行中 · 本地推理");
      setError("");
    } catch (e) {
      setGestureOn(false);
      setGestureStatus("手势模型初始化失败");
      setError(e instanceof Error ? e.message : "MediaPipe 初始化失败");
    }
  };

  const toggleASR = () => {
    try {
      if (listening) { voice.current?.stopASR(); setListening(false); }
      else { voice.current?.startASR(); setListening(true); }
    } catch (e) { setError(e instanceof Error ? e.message : "语音识别启动失败"); }
  };

  const cycleMode = () => setMode(v => MODES[(MODES.indexOf(v) + 1) % MODES.length]);
  const latest = events[0];
  const eventCount = events.length;
  const modalityCounts = events.reduce((a: Record<string, number>, e: any) => {
    const k = e?.payload?.modality || e?.event || "other"; a[k] = (a[k] || 0) + 1; return a;
  }, {});

  return (
    <main className="client-shell">
      <header className="topbar">
        <div className="brand-lockup"><div className="brand-mark"><Orbit size={21}/></div><div><b>LAAP <em>NEXUS</em></b><span>DIGITAL LIFE INTERFACE · V6.11.1</span></div></div>
        <div className="topbar-right"><span className="runtime-pill"><i className={connected ? "pulse live" : "pulse"}/>{connected ? "RUNTIME ONLINE" : "LOCAL MODE"}</span><span className="secure-pill"><ShieldCheck size={14}/> AUTHORITY GUARDED</span></div>
      </header>

      <section className="hero-grid">
        <div className="presence-panel glass">
          <div className="panel-kicker"><span>01 / COGNITIVE PRESENCE</span><span className="live-label"><i/> {connected ? "SYNCHRONIZED" : "STANDBY"}</span></div>
          <div className="presence-content">
            <div className="nexus-orb"><div className="orb-track track-a"/><div className="orb-track track-b"/><div className="orb-core"><span>ARIS</span></div><div className="orb-crosshair"/></div>
            <div className="presence-copy"><div className="eyebrow">NEXUS · COGNITIVE CORE</div><h1>{assistant}</h1><p>感知 · 世界建模 · 推理 · 表达 · 记忆</p><div className="signal-row"><span><i className="signal-dot cyan"/> PERCEPTION</span><span><i className="signal-dot violet"/> REASONING</span><span><i className="signal-dot green"/> MEMORY</span></div></div>
          </div>
          <div className="panel-foot"><span>SESSION / {latest?.session_id?.slice?.(0, 12) || "LOCAL-SESSION"}</span><span>EVENTS / {eventCount.toString().padStart(2, "0")}</span><span>PROTOCOL / DUPLEX</span></div>
        </div>

        <div className="sensor-panel glass">
          <div className="panel-kicker"><span>02 / PERCEPTION ARRAY</span><span className="sensor-state"><CircleDot size={12}/> {cameraOn ? "SENSOR ACTIVE" : "SENSOR IDLE"}</span></div>
          <div className="sensor-view">
            <video ref={video} muted playsInline className={cameraOn ? "camera-feed visible" : "camera-feed"}/>
            <canvas ref={overlay} className="landmark-layer"/>
            {!cameraOn && <div className="sensor-placeholder"><div className="scan-rings"><Camera size={30}/></div><b>视觉传感器待命</b><span>启用摄像头以接入实时感知与手势控制</span></div>}
            {hud && <><div className="scanline"/><div className="corner c1"/><div className="corner c2"/><div className="corner c3"/><div className="corner c4"/><div className="sensor-reticle">LIVE INPUT · RGB</div></>}
            {gestureOn && <div className="gesture-chip"><Hand size={13}/> {gesture?.gesture || "HAND TRACKING"} · {Math.round((gesture?.score || 0) * 100)}%</div>}
          </div>
          <div className="sensor-controls">
            {!cameraOn ? <button onClick={startCamera}><Camera size={15}/> 启用视觉</button> : <button onClick={stopCamera}><CameraOff size={15}/> 关闭视觉</button>}
            <button className={gestureOn ? "selected" : ""} onClick={gestureOn ? () => { gestureStop.current?.(); gestureStop.current = null; setGestureOn(false); setGestureStatus("手势识别已暂停"); } : enableGestures}><Hand size={15}/> {gestureOn ? "暂停手势" : "手势控制"}</button>
          </div>
          <div className="gesture-status"><span>{gestureStatus}</span><span>LAST / {lastGesture}</span></div>
        </div>
      </section>

      <section className="workspace-grid">
        <div className="visual-panel glass">
          <div className="panel-kicker"><span>03 / MULTIMODAL VISUAL INTELLIGENCE</span><span className="mode-indicator"><Waves size={13}/> {MODE_LABELS[mode]}</span></div>
          <nav className="mode-tabs" aria-label="可视化模式">{MODES.map(m => <button key={m} className={mode === m ? "active" : ""} onClick={() => setMode(m)}>{MODE_LABELS[m]}</button>)}</nav>
          {mode === "overview" && <div className="overview-viz">
            <div className="viz-core"><div className="viz-core-inner"><Sparkles size={24}/><b>NEXUS</b><small>COGNITIVE LOOP</small></div></div>
            <div className="orbit-node node-perception"><Eye size={17}/><b>感知</b><small>MEDIA INPUT</small></div><div className="orbit-node node-world"><Orbit size={17}/><b>世界模型</b><small>WORLD STATE</small></div><div className="orbit-node node-plan"><Layers3 size={17}/><b>决策规划</b><small>POLICY PROPOSAL</small></div><div className="orbit-node node-memory"><Activity size={17}/><b>记忆学习</b><small>TRACE STORE</small></div>
            <div className="orbit-line line-one"/><div className="orbit-line line-two"/><div className="orbit-line line-three"/><div className="orbit-line line-four"/>
          </div>}
          {mode === "perception" && <div className="metric-grid">{["text","audio","video","sensor"].map(k => <div className="metric-card" key={k}><span>{k.toUpperCase()}</span><b>{modalityCounts[k] || 0}</b><small>observed events</small><div className="metric-bar"><i style={{width: Math.min(100, (modalityCounts[k] || 0) * 12) + "%"}}/></div></div>)}</div>}
          {mode === "world" && <div className="world-state"><div className="world-map"><div className="world-grid-lines"/><div className="world-point p-a"/><div className="world-point p-b"/><div className="world-point p-c"/><div className="world-link l-a"/><div className="world-link l-b"/></div><div className="world-legend"><span><i/> ENTITY / OBJECT</span><span><i/> RELATION / EVENT</span><small>此视图为客户端状态可视化层；权威世界状态来自 NEXUS Runtime。</small></div></div>}
          {mode === "trajectory" && <div className="trajectory-list">{events.slice(0, 7).map((e, i) => <div className="trajectory-item" key={e.sequence + "-" + i}><i/><div><b>{e.event || "event"}</b><small>{e.payload?.modality || "runtime"} · seq {e.sequence}</small></div><time>{new Date((e.timestamp || 0) * 1000).toLocaleTimeString()}</time></div>)}{!events.length && <div className="empty-state">等待认知事件流接入…</div>}</div>}
          <div className="visual-foot"><span>VISUALIZATION / CLIENT-SIDE PROJECTION</span><button onClick={cycleMode}>切换视图 <ChevronRight size={14}/></button></div>
        </div>

        <div className="stream-panel glass">
          <div className="panel-kicker"><span>04 / LIVE EVENT STREAM</span><span className="stream-count">{eventCount} EVENTS</span></div>
          <div className="stream-list">{events.slice(0, 8).map((e, i) => <div className="stream-event" key={e.sequence + "-" + i}><div className="event-icon"><Radio size={14}/></div><div className="event-copy"><b>{e.event || "runtime.event"}</b><small>{e.payload?.modality || "semantic"} · #{e.sequence}</small></div><time>{new Date((e.timestamp || 0) * 1000).toLocaleTimeString()}</time></div>)}{!events.length && <div className="empty-state">全双工事件流等待连接</div>}</div>
          <div className="stream-footer"><span><i className={connected ? "signal-dot green" : "signal-dot"}/>{connected ? "TRANSPORT CONNECTED" : "TRANSPORT DISCONNECTED"}</span><span>BOUNDED VIEW · 32 EVENTS</span></div>
        </div>
      </section>

      <section className="compiled-panel glass">
        <div className="panel-kicker"><span>05 / TRUSTED UI RENDERER</span><span>UI IR → SANDBOXED CLIENT RENDERER</span></div>
        <div ref={mount} className="compiled-content">{!program && <div className="empty-state">等待 NEXUS 下发结构化 UI Program…</div>}</div>
      </section>

      <footer className="command-dock glass">
        <div className="dock-brand"><div className="mini-orb"/><span>COMMAND LINK</span></div>
        <div className="composer"><input value={input} onChange={e => setInput(e.target.value)} onKeyDown={e => e.key === "Enter" && send()} placeholder="向 ARIS 输入指令或研究问题…" aria-label="向 ARIS 输入消息"/><button onClick={send} aria-label="发送"><Send size={17}/></button></div>
        <div className="dock-actions"><button className={listening ? "selected" : ""} onClick={toggleASR}>{listening ? <MicOff size={16}/> : <Mic size={16}/>}<span>语音</span></button><button onClick={() => voice.current?.speak(assistant)}><Volume2 size={16}/><span>播报</span></button><button onClick={() => { if (!duplex.current?.interrupt("user")) setError("当前连接不可用，无法发送中断信号"); }}><Pause size={16}/><span>中断</span></button></div>
      </footer>
      {error && <div className="toast" role="status"><span>{error}</span><button onClick={() => setError("")}><X size={14}/></button></div>}
    </main>
  );
}

function drawLandmarks(canvas: HTMLCanvasElement | null, hands: Array<Array<{x:number;y:number}>>) {
  if (!canvas) return;
  const rect = canvas.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  if (canvas.width !== Math.round(rect.width * dpr) || canvas.height !== Math.round(rect.height * dpr)) {
    canvas.width = Math.round(rect.width * dpr); canvas.height = Math.round(rect.height * dpr);
  }
  const ctx = canvas.getContext("2d"); if (!ctx) return;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, rect.width, rect.height);
  const links = [[0,1],[1,2],[2,3],[3,4],[0,5],[5,6],[6,7],[7,8],[5,9],[9,10],[10,11],[11,12],[9,13],[13,14],[14,15],[15,16],[13,17],[17,18],[18,19],[19,20],[0,17]];
  for (const hand of hands) {
    ctx.strokeStyle = "rgba(112,235,255,.86)"; ctx.lineWidth = 1.5; ctx.shadowBlur = 8; ctx.shadowColor = "#53dcff";
    for (const [a,b] of links) { const p=hand[a], q=hand[b]; if (!p || !q) continue; ctx.beginPath(); ctx.moveTo((1-p.x)*rect.width,p.y*rect.height); ctx.lineTo((1-q.x)*rect.width,q.y*rect.height); ctx.stroke(); }
    ctx.fillStyle = "#d8fbff";
    for (const p of hand) { ctx.beginPath(); ctx.arc((1-p.x)*rect.width,p.y*rect.height,2.3,0,Math.PI*2); ctx.fill(); }
  }
}
