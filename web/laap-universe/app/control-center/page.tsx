"use client";

import { useEffect, useState } from "react";
import type { ReactNode } from "react";

import Link from "next/link";
import { Activity, ArrowUpRight, Bot, CheckCircle2, CircleDashed, GitBranch, GitPullRequest, Layers3, ShieldCheck, TriangleAlert, Workflow } from "lucide-react";
import { projectStatus, statusCounts, type StatusItem } from "../../lib/project-status";
import "./control-center.css";
import { laapApi, type SystemStatus } from "../../lib/api";

const legend = [
  ["MERGED", "mainline", "Verified as merged into main."],
  ["IMPLEMENTED_BRANCH", "branch", "Implemented, but isolated on a feature branch."],
  ["OPEN_PR", "review", "Open pull request awaiting merge/hardening."],
  ["PLANNED", "planned", "Architecture target, not yet implemented."],
  ["VERIFIED", "verified", "Evidence-level verification state."],
  ["UNVERIFIED", "unverified", "Exists as a claim/proposal, not verified."],
] as const;

export default function ControlCenter() {
  const [system, setSystem] = useState<SystemStatus | null>(null);
  useEffect(() => { let live = true; laapApi.systemStatus().then((value) => { if (live) setSystem(value); }).catch(() => undefined); return () => { live = false; }; }, []);
  const webCounts = statusCounts(projectStatus.web);
  const backendCounts = statusCounts(projectStatus.backend);
  const implemented = projectStatus.backend.length + projectStatus.web.length;

  return (
    <main className="cc-shell">
      <header className="cc-topbar glass">
        <Link className="cc-brand" href="/">
          <span className="cc-mark">λ</span>
          <span><strong>LAAP</strong><small>RESEARCH CONTROL CENTER</small></span>
        </Link>
        <div className="cc-topmeta">
          <span className="cc-live"><i /> {system?.status === "ok" ? "API ONLINE" : "STATUS SNAPSHOT"}</span>
          <span>{projectStatus.asOf} · API {system?.api_version ?? "—"}</span>
          <Link href="/universe">Open Universe →</Link>
        </div>
      </header>

      <section className="cc-hero">
        <div>
          <div className="cc-kicker"><Activity size={14} /> ENGINEERING OBSERVATORY</div>
          <h1>Know exactly <em>where LAAP is.</em></h1>
          <p>This page separates what is merged into <b>main</b>, what exists on research branches, what is under review, and what is still missing. It is deliberately conservative: implementation is not the same thing as verification.</p>
        </div>
        <div className="cc-main-card glass">
          <span>MAINLINE</span>
          <strong>V0.3</strong>
          <small>Web Mathematical Universe</small>
          <code>{projectStatus.main.sha.slice(0, 12)}…</code>
        </div>
      </section>

      <section className="cc-metrics">
        <Metric icon={<Layers3 />} value={String(implemented)} label="implemented milestones" />
        <Metric icon={<GitBranch />} value={String(backendCounts.IMPLEMENTED_BRANCH ?? 0)} label="backend branch milestones" />
        <Metric icon={<GitPullRequest />} value={String(webCounts.OPEN_PR ?? 0)} label="open web PRs" />
        <Metric icon={<ShieldCheck />} value="FIREWALL" label="verification boundary" />
      </section>

      <section className="cc-grid">
        <div className="glass cc-panel">
          <PanelTitle kicker="FRONTEND" title="Webline" icon={<Workflow />} />
          <div className="timeline">{projectStatus.web.map((item) => <TimelineItem key={item.id} item={item} />)}</div>
        </div>
        <div className="glass cc-panel">
          <PanelTitle kicker="BACKEND" title="Mathematical Research OS" icon={<Bot />} />
          <div className="timeline">{projectStatus.backend.map((item) => <TimelineItem key={item.id} item={item} />)}</div>
        </div>
      </section>

      <section className="cc-grid cc-lower">
        <div className="glass cc-panel">
          <PanelTitle kicker="SYSTEM PIPELINE" title="Current end-to-end chain" icon={<Workflow />} />
          <div className="pipeline">
            {["Data Federation", "MUG / Graph", "Research Scheduler", "Model Fabric", "Experiment + Failure", "Proof Mining", "Lean Verification", "Web / Arena"].map((x, i) => (
              <div className="pipe-node" key={x}><span>{String(i + 1).padStart(2, "0")}</span><strong>{x}</strong>{i < 7 && <b>→</b>}</div>
            ))}
          </div>
          <div className="truth-note"><ShieldCheck size={16} /><span><b>Verification Firewall:</b> model output, RAG, experiments and mined proofs remain non-verified evidence until an authoritative verifier produces the required evidence.</span></div>
        </div>
        <div className="glass cc-panel">
          <PanelTitle kicker="NEXT GATES" title="What blocks production" icon={<TriangleAlert />} />
          <ul className="gap-list">{projectStatus.gaps.map((gap) => <li key={gap}><CircleDashed size={14} />{gap}</li>)}</ul>
        </div>
      </section>

      <section className="glass cc-panel cc-legend">
        <PanelTitle kicker="TRUTH MODEL" title="Status semantics" icon={<CheckCircle2 />} />
        <div className="legend-grid">{legend.map(([key, short, detail]) => <div key={key} className="legend-item"><StatusBadge status={key as StatusItem["status"]}/><span><b>{short}</b>{detail}</span></div>)}</div>
      </section>
    </main>
  );
}

function Metric({icon, value, label}:{icon:ReactNode;value:string;label:string}) {
  return <div className="glass cc-metric"><div>{icon}</div><strong>{value}</strong><span>{label}</span></div>;
}

function PanelTitle({kicker,title,icon}:{kicker:string;title:string;icon:React.ReactNode}) {
  return <div className="cc-panel-title"><div><span>{kicker}</span><h2>{title}</h2></div><i>{icon}</i></div>;
}

function TimelineItem({item}:{item:StatusItem}) {
  return <article className="timeline-item">
    <div className="timeline-dot" data-status={item.status}/>
    <div className="timeline-copy">
      <div className="timeline-head"><strong>{item.version} · {item.label}</strong><StatusBadge status={item.status}/></div>
      <p>{item.detail}</p>
      <div className="timeline-meta">{item.branch && <code>{item.branch}</code>}{item.pr && <span>{item.pr}</span>}</div>
    </div>
  </article>;
}

function StatusBadge({status}:{status:StatusItem["status"]}) {
  return <span className={"status-badge status-"+status.toLowerCase()}>{status.replace("_"," ")}</span>;
}
