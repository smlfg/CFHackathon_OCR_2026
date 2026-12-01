import type { AgentStatus, GovernanceStage, Provenance } from "../types";

const STATUS_STYLE: Record<string, string> = {
  running: "bg-sky-500/15 text-sky-300 border-sky-500/40",
  waiting: "bg-amber-500/15 text-amber-300 border-amber-500/40",
  failed: "bg-rose-500/15 text-rose-300 border-rose-500/40",
  rejected: "bg-rose-500/15 text-rose-300 border-rose-500/40",
  completed: "bg-indigo-500/15 text-indigo-300 border-indigo-500/40",
  verified: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40",
  accepted: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40",
  integrated: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40",
};

export function StatusBadge({ status }: { status: AgentStatus | string }) {
  const s = (status || "waiting").toLowerCase();
  const cls = STATUS_STYLE[s] ?? "bg-slate-700/40 text-slate-300 border-slate-600";
  const dotCls =
    s === "running"
      ? "bg-sky-400"
      : s === "verified" || s === "accepted" || s === "integrated"
      ? "bg-emerald-400"
      : s === "failed" || s === "rejected"
      ? "bg-rose-400"
      : s === "completed"
      ? "bg-indigo-400"
      : "bg-amber-400";
  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 text-[11px] font-medium uppercase tracking-wider rounded border ${cls}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${dotCls}`} />
      {s}
    </span>
  );
}

const PROV_LABELS: Record<Provenance | string, { label: string; cls: string }> = {
  local_dev: { label: "LOCAL DEV (24)", cls: "bg-slate-800 text-slate-300 border-slate-700" },
  validation_val96: { label: "VAL96 (96)", cls: "bg-cyan-950/60 text-cyan-300 border-cyan-700/50" },
  promotion_gate: { label: "PROMOTION GATE", cls: "bg-violet-950/60 text-violet-300 border-violet-700/50" },
  holdout: { label: "UNTOUCHED HOLDOUT", cls: "bg-emerald-950/60 text-emerald-300 border-emerald-700/50" },
  logged_measurement: { label: "LOGGED MEASUREMENT", cls: "bg-slate-800 text-slate-300 border-slate-700" },
  unverified_claim: { label: "UNVERIFIED CLAIM", cls: "bg-rose-950/60 text-rose-300 border-rose-700/50" },
};

export function ProvenanceBadge({ provenance }: { provenance?: string }) {
  const p = PROV_LABELS[provenance || "local_dev"] ?? {
    label: (provenance || "local").toUpperCase(),
    cls: "bg-slate-800 text-slate-300 border-slate-700",
  };
  return (
    <span className={`inline-flex items-center px-1.5 py-0.5 text-[10px] mono font-medium rounded border ${p.cls}`}>
      {p.label}
    </span>
  );
}

const GOV_LABELS: Record<GovernanceStage | string, { label: string; cls: string }> = {
  proposed: { label: "1. Proposed", cls: "text-slate-300 bg-slate-800/80 border-slate-700" },
  locally_measured: { label: "2. Locally Measured", cls: "text-sky-300 bg-sky-950/50 border-sky-800/60" },
  statistically_verified: { label: "3. Stat. Verified", cls: "text-violet-300 bg-violet-950/50 border-violet-800/60" },
  lead_approved: { label: "4. Lead Approved", cls: "text-teal-300 bg-teal-950/50 border-teal-800/60" },
  integrated: { label: "5. Integrated", cls: "text-emerald-300 bg-emerald-950/50 border-emerald-700/60" },
};

export function GovernanceBadge({ stage }: { stage?: string }) {
  const g = GOV_LABELS[stage || "proposed"] ?? GOV_LABELS.proposed;
  return (
    <span className={`inline-flex items-center px-1.5 py-0.5 text-[10px] font-medium rounded border ${g.cls}`}>
      {g.label}
    </span>
  );
}

export function DeltaBadge({ delta, digits = 4 }: { delta: number | null | undefined; digits?: number }) {
  if (delta === null || delta === undefined) return <span className="text-slate-500 mono">—</span>;
  const sign = delta > 0 ? "+" : "";
  const cls =
    delta > 1e-4
      ? "text-emerald-400"
      : delta < -1e-4
      ? "text-rose-400"
      : "text-slate-400";
  return <span className={`mono tabular font-medium ${cls}`}>{sign}{delta.toFixed(digits)}</span>;
}

export function fmtScore(v: number | null | undefined, digits = 4): string {
  if (v === null || v === undefined) return "—";
  return v.toFixed(digits);
}
