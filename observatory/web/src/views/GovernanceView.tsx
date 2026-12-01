import { useEffect, useState } from "react";
import { Lock, ShieldAlert, CheckCircle2, FileText } from "lucide-react";
import { apiGet } from "../api";
import type { ContractItem, Experiment, Mode } from "../types";
import { DeltaBadge, fmtScore, GovernanceBadge, ProvenanceBadge, StatusBadge } from "../components/Badges";

interface GovRes {
  mode: Mode;
  is_demo: boolean;
  stages: string[];
  ladder: Record<string, Experiment[]>;
  proposals: Array<Record<string, any>>;
  adrs: Array<{ id: string; title: string; date: string; status: string; choice: string; evidence: string; revisit: string; source: string }>;
  open_decisions: Array<{ id: string; question: string; leaning: string; status: string }>;
  upstream_doc: { mission_id: string | null; decided: Array<{ id: string; topic: string; decision: string }>; open: Array<{ id: string; topic: string; status: string }> };
  contract_status: ContractItem[];
  read_only: boolean;
  write_endpoints_enabled: boolean;
}

export function GovernanceView({ mode }: { mode: Mode }) {
  const [data, setData] = useState<GovRes | null>(null);

  useEffect(() => {
    apiGet<GovRes>("/api/governance", mode).then(setData);
  }, [mode]);

  if (!data) {
    return <div className="p-8 text-slate-400 mono text-sm">Loading governance & ADRs…</div>;
  }

  return (
    <div className="space-y-6">
      {/* Safety Banner */}
      <div className="bg-[#0f141c] border border-emerald-800/50 rounded-lg px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-2 text-emerald-300">
          <Lock className="w-4 h-4 shrink-0" />
          <span>
            <b>Read-Only Governance Boundary Active:</b> UI visualizes evidence only (`write_endpoints_enabled = false`).
            Score gains never auto-promote; no writes to ground truth, official scorers, or holdouts.
          </span>
        </div>
        <span className="mono text-[11px] text-slate-400">Research Lead: Claude · UI: Gemini</span>
      </div>

      {/* 5-Stage Promotion Ladder */}
      <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4 space-y-3">
        <h2 className="text-sm font-semibold text-slate-100">5-Stage Evidence & Promotion Ladder</h2>
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
          {data.stages.map((st) => {
            const list = data.ladder[st] || [];
            return (
              <div key={st} className="bg-[#111722] border border-[#1f2937] rounded p-3 space-y-2">
                <div className="flex items-center justify-between">
                  <GovernanceBadge stage={st} />
                  <span className="mono text-xs text-slate-400">{list.length}</span>
                </div>
                <div className="space-y-1.5 max-h-48 overflow-y-auto">
                  {list.slice(0, 8).map((e) => (
                    <div key={e.exp_id} className="p-2 rounded bg-[#090c10] border border-[#1f2937] text-[11px]">
                      <div className="flex justify-between items-center">
                        <span className="mono text-sky-300 truncate">{e.exp_id}</span>
                        <span className="mono text-slate-200">{fmtScore(e.metrics?.final, 3)}</span>
                      </div>
                      <div className="text-slate-400 truncate mt-0.5">{e.label || e.hypothesis}</div>
                    </div>
                  ))}
                  {list.length === 0 && <div className="text-[11px] text-slate-600 italic">Empty stage</div>}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Proposals + ADRs */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
            <ShieldAlert className="w-4 h-4 text-violet-400" />
            Promotion Gate Proposals ({data.proposals.length})
          </h3>
          {data.proposals.length === 0 ? (
            <div className="text-xs text-slate-400">No structured proposals in `shared/proposals/*.json` yet.</div>
          ) : (
            <div className="space-y-2">
              {data.proposals.map((p) => (
                <div key={p.proposal_id} className="p-3 rounded bg-[#111722] border border-[#1f2937] text-xs space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="mono font-semibold text-sky-300">{p.proposal_id}</span>
                      <span className="mono text-slate-400">({p.exp_id})</span>
                      <StatusBadge status={p.state} />
                    </div>
                    <ProvenanceBadge provenance={p.provenance} />
                  </div>
                  <div className="text-slate-200">{p.rationale}</div>
                  <div className="flex flex-wrap gap-3 mono text-[11px] text-slate-400">
                    <span>ΔFINAL: <DeltaBadge delta={p.delta_final} /></span>
                    {p.ci95 && <span>CI95: [{p.ci95[0]}, {p.ci95[1]}]</span>}
                    {p.sign_test_p !== undefined && <span>p = {p.sign_test_p}</span>}
                    <span>{p.n_improved}W / {p.n_regressed}L</span>
                    {p.adr_id && <span className="text-violet-300">{p.adr_id}</span>}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
            <FileText className="w-4 h-4 text-sky-400" />
            Architecture Decision Records ({data.adrs.length})
          </h3>
          <div className="space-y-2 max-h-80 overflow-y-auto">
            {data.adrs.map((a) => (
              <div key={a.id} className="p-3 rounded bg-[#111722] border border-[#1f2937] text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="mono font-semibold text-violet-300">{a.id} — {a.title}</span>
                  <StatusBadge status={a.status} />
                </div>
                <div className="text-slate-300"><b>Choice:</b> {a.choice}</div>
                <div className="text-slate-400"><b>Evidence:</b> {a.evidence}</div>
                <div className="text-[10px] mono text-slate-500">{a.source} · {a.date}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Data Contract Readiness & Open Decisions */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100">Claude Autoresearch Data Contract Status</h3>
          <div className="space-y-1.5 text-xs">
            {data.contract_status.map((c) => (
              <div key={c.name} className="flex items-center justify-between bg-[#111722] border border-[#1f2937] rounded px-3 py-2">
                <div>
                  <div className="mono text-slate-200">{c.name}</div>
                  <div className="text-[11px] text-slate-400">{c.purpose}</div>
                </div>
                <div className="flex items-center gap-2 mono">
                  <span className="text-slate-400">{c.count}</span>
                  {c.present ? (
                    <span className="text-emerald-400 flex items-center gap-1"><CheckCircle2 className="w-3.5 h-3.5" /> active</span>
                  ) : (
                    <span className="text-slate-500">optional</span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4 space-y-3">
          <h3 className="text-sm font-semibold text-slate-100">Open Decisions & Protocol Rules</h3>
          <div className="space-y-1.5 max-h-72 overflow-y-auto text-xs">
            {data.upstream_doc.decided.map((d) => (
              <div key={d.id} className="bg-[#111722] border border-emerald-900/40 rounded px-3 py-2">
                <span className="mono text-emerald-400 font-semibold">{d.id} · {d.topic}:</span>{" "}
                <span className="text-slate-300">{d.decision}</span>
              </div>
            ))}
            {data.open_decisions.map((od) => (
              <div key={od.id} className="bg-[#111722] border border-amber-900/40 rounded px-3 py-2 flex justify-between gap-2">
                <div>
                  <span className="mono text-amber-300 font-semibold">{od.id}:</span>{" "}
                  <span className="text-slate-200">{od.question}</span>
                </div>
                <span className="mono text-[10px] text-amber-400 shrink-0">{od.status}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
