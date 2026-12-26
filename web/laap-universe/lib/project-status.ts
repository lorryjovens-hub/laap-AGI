export type StatusKind = "MERGED" | "IMPLEMENTED_BRANCH" | "OPEN_PR" | "PLANNED" | "VERIFIED" | "UNVERIFIED";

export type StatusItem = {
  id: string;
  label: string;
  version: string;
  status: StatusKind;
  detail: string;
  branch?: string;
  pr?: string;
};

export const projectStatus = {
  asOf: "2026-12-13",
  main: {
    sha: "226e303b3332ddcb138d532979e137466839f2f2",
    baseline: "Web Mathematical Universe v0.3 (merged); V0.4 + Control Center are on the integration candidate",
  },
  web: [
    { id: "web-v01", label: "Spatial frontend", version: "V0.1", status: "MERGED", detail: "Next.js + R3F spatial universe shell", branch: "feat/math-universe-web-v1", pr: "#53" },
    { id: "web-v02", label: "MUG integration", version: "V0.2", status: "MERGED", detail: "Typed API adapter, MUG tiles, node inspector and evidence state", branch: "feat/math-universe-web-v02", pr: "#54" },
    { id: "web-v03", label: "Spatial Research OS", version: "V0.3", status: "MERGED", detail: "2D/3D graph, navigator, filters and live research stream", branch: "feat/math-universe-web-v03-complete", pr: "#55" },
    { id: "web-v04", label: "Research OS hardening", version: "V0.4", status: "OPEN_PR", detail: "Command palette, loading/error states, search normalization and graph LOD", branch: "feat/math-universe-web-v04-research-os", pr: "#56" },
    { id: "integration-v36", label: "Unified V3.6 integration candidate", version: "V3.6", status: "OPEN_PR", detail: "Synchronized frontend/backend promotion candidate; not yet merged into main", branch: "feat/math-mainline-v36-integration", pr: "#60" },
  ] satisfies StatusItem[],
  backend: [
    { id: "math-v27", label: "Research OS kernel", version: "V2.7", status: "IMPLEMENTED_BRANCH", detail: "Canonical identity, evidence kernel and event/outbox kernel", branch: "feat/math-v27-research-os-kernel" },
    { id: "math-v28", label: "Experiment + Failure Graph", version: "V2.8", status: "IMPLEMENTED_BRANCH", detail: "Deterministic experiment contracts and retained failure memory", branch: "feat/math-v28-experiment-failure-graph" },
    { id: "math-v29", label: "Model Fabric + Frontier", version: "V2.9", status: "IMPLEMENTED_BRANCH", detail: "Model routing and evidence-aware frontier ranking", branch: "feat/math-v29-model-fabric-frontier" },
    { id: "math-v30", label: "Research Scheduler", version: "V3.0", status: "IMPLEMENTED_BRANCH", detail: "Research DAG scheduling, leases, retries and execution plane", branch: "feat/math-v30-research-scheduler" },
    { id: "math-v31", label: "Research Feedback", version: "V3.1", status: "IMPLEMENTED_BRANCH", detail: "Result, counterexample and failure feedback loop", branch: "feat/math-v31-research-feedback" },
    { id: "math-v32", label: "AI Math Federation", version: "V3.2", status: "IMPLEMENTED_BRANCH", detail: "OpenAI/Anthropic frontier-math source federation and provenance", branch: "feat/math-v32-ai-math-federation" },
    { id: "math-v33", label: "AI Proof Mining", version: "V3.3", status: "IMPLEMENTED_BRANCH", detail: "Proof strategy, technique, similarity and discovery bridges", branch: "feat/math-v33-ai-proof-mining" },
    { id: "math-v34", label: "Lean Proof Mining", version: "V3.4", status: "IMPLEMENTED_BRANCH", detail: "Lean declaration/dependency mining with explicit non-verification boundary", branch: "feat/math-v34-lean-proof-mining" },
    { id: "math-v35", label: "Mathlib Proof Transfer", version: "V3.5", status: "IMPLEMENTED_BRANCH", detail: "Source-revision-aware proof transfer and Lean verification bridge", branch: "feat/math-v35-proof-transfer", pr: "#51" },
    { id: "math-v36", label: "Autonomous Proof Execution", version: "V3.6", status: "IMPLEMENTED_BRANCH", detail: "Autonomous proof execution loop; currently stacked off mainline", branch: "feat/math-v36-autonomous-proof-execution", pr: "#52" },
  ] satisfies StatusItem[],
  gaps: [
    "Run and pass the combined frontend/backend/Lean CI gate for the V3.6 integration candidate.",
    "Reconcile the V2.7–V3.6 math backend branch chain with current main.",
    "Expose backend health, readiness, queue, Lean and MUG telemetry to the UI.",
    "Add CI gates for frontend typecheck/build and backend unit/integration tests.",
    "Replace static project status with a signed/generated status artifact from CI/GitHub.",
    "Add production Postgres, event bus, vector index, object store and observability wiring.",
  ],
} as const;

export const statusCounts = (items: readonly StatusItem[]) =>
  items.reduce<Record<StatusKind, number>>((acc, item) => {
    acc[item.status] = (acc[item.status] ?? 0) + 1;
    return acc;
  }, {} as Record<StatusKind, number>);
