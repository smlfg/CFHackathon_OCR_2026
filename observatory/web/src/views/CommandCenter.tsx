import { Activity, AlertTriangle, ArrowUpRight, Cpu, Layers, ShieldCheck, Terminal } from "lucide-react";
import type { OverviewResponse } from "../types";
import { DeltaBadge, fmtScore, GovernanceBadge, ProvenanceBadge, StatusBadge } from "../components/Badges";

interface Props {
  data: OverviewResponse | null;
  onInspectTable: (tid: string, dataset?: string) => void;
  onNavigate: (tab: string) => void;
}

export function CommandCenter({ data, onInspectTable, onNavigate }: Props) {
  if (!data) {
    return <div className="p-8 text-slate-400 mono text-sm">Loading command center telemetry…</div>;
  }

  const { runtime, baseline, latest_improvement, experiment_status_counts, blockers, recent_experiments } = data;
  const counts = experiment_status_counts || {};

  return (
    <div className="space-y-6">
      {/* 5-Second KPI Strip */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-3">
        <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase tracking-wider">
            <span>Live Active Agents</span>
            <Activity className="w-4 h-4 text-sky-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-semibold mono tabular text-slate-100">{runtime.active_agents_count}</span>
            <span className="text-xs text-slate-400">/ {runtime.agents.length} tracked</span>
          </div>
          <div className="mt-2 text-[11px] text-slate-400 flex flex-wrap gap-2">
            <span>Host workers: <b className="text-slate-200 mono">{runtime.active_worker_processes}</b></span>
            <span>MLX: <b className={runtime.mlx.reachable ? "text-emerald-400" : "text-slate-500"}>{runtime.mlx.reachable ? (runtime.mlx.loaded ? "loaded" : "idle") : "offline"}</b></span>
          </div>
        </div>

        <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase tracking-wider">
            <span>Verified Baseline</span>
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-semibold mono tabular text-emerald-400">{fmtScore(baseline.metrics?.final)}</span>
            <span className="text-xs text-slate-400 truncate">{baseline.label}</span>
          </div>
          <div className="mt-2 flex items-center gap-1.5 flex-wrap">
            <ProvenanceBadge provenance={baseline.provenance} />
            <GovernanceBadge stage={baseline.governance_stage} />
          </div>
        </div>

        <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase tracking-wider">
            <span>Latest Improvement</span>
            <ArrowUpRight className="w-4 h-4 text-sky-400" />
          </div>
          {latest_improvement ? (
            <>
              <div className="mt-2 flex items-baseline gap-2">
                <span className="text-2xl font-semibold mono tabular text-slate-100">{fmtScore(latest_improvement.metrics?.final)}</span>
                <DeltaBadge delta={latest_improvement.delta_final} />
              </div>
              <div className="mt-2 flex items-center gap-1.5 flex-wrap">
                <ProvenanceBadge provenance={latest_improvement.provenance} />
                <GovernanceBadge stage={latest_improvement.governance_stage} />
              </div>
            </>
          ) : (
            <div className="mt-3 text-xs text-slate-500">No improvement logged beyond baseline.</div>
          )}
        </div>

        <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase tracking-wider">
            <span>Experiment States</span>
            <Layers className="w-4 h-4 text-indigo-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-semibold mono tabular text-slate-100">{data.total_experiments}</span>
            <span className="text-xs text-slate-400">total</span>
          </div>
          <div className="mt-2 grid grid-cols-5 gap-1 text-[10px] mono text-center">
            <div className="bg-sky-950/50 text-sky-300 rounded px-1 py-0.5" title="Running">R:{counts.running || 0}</div>
            <div className="bg-amber-950/50 text-amber-300 rounded px-1 py-0.5" title="Waiting">W:{counts.waiting || 0}</div>
            <div className="bg-rose-950/50 text-rose-300 rounded px-1 py-0.5" title="Failed">F:{counts.failed || 0}</div>
            <div className="bg-indigo-950/50 text-indigo-300 rounded px-1 py-0.5" title="Completed">C:{counts.completed || 0}</div>
            <div className="bg-emerald-950/50 text-emerald-300 rounded px-1 py-0.5" title="Verified">V:{counts.verified || 0}</div>
          </div>
        </div>

        <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4">
          <div className="flex items-center justify-between text-xs text-slate-400 uppercase tracking-wider">
            <span>Scorer Calls & Blockers</span>
            <AlertTriangle className={`w-4 h-4 ${blockers.length > 0 ? "text-amber-400" : "text-slate-500"}`} />
          </div>
          <div className="mt-2 flex items-baseline gap-3">
            <div>
              <span className="text-2xl font-semibold mono tabular text-slate-100">{data.scorer_calls_consumed}</span>
              <span className="text-xs text-slate-400 ml-1">runs</span>
            </div>
            <div className="text-xs text-amber-300 mono">{blockers.length} alerts</div>
          </div>
          <div className="mt-2 text-[11px] text-slate-400 truncate">
            {data.upstream_mission_id ? `Mission ${data.upstream_mission_id}` : "Observatory read-only"}
          </div>
        </div>
      </div>

      {/* Live Agent Status Table */}
      <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg overflow-hidden">
        <div className="px-4 py-3 border-b border-[#1f2937] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Cpu className="w-4 h-4 text-sky-400" />
            <h2 className="text-sm font-semibold text-slate-100">Live Agent Telemetry</h2>
            <span className="text-xs text-slate-500">(verified from heartbeats, docker top, and OS processes — idle sessions never shown as running)</span>
          </div>
          <button onClick={() => onNavigate("landscape")} className="text-xs text-sky-400 hover:text-sky-300">
            Open Experiment Landscape →
          </button>
        </div>
        {runtime.agents.length === 0 ? (
          <div className="p-6 text-sm text-slate-400 flex flex-col gap-1">
            <div><span className="text-slate-200 font-medium">0 agents actively running right now.</span> No live `shared/agents/*.json` heartbeats, running `ts-variant-*` containers, or active worker processes detected.</div>
            <div className="text-xs text-slate-500">Switch to <span className="text-amber-300">DEMO FIXTURE (3-AGENT)</span> in the top bar to inspect a 3-agent parallel run, or emit heartbeats per <span className="mono text-slate-300">observatory/DATA_CONTRACT.md</span>.</div>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#111722] text-slate-400 uppercase tracking-wider text-[10px]">
                <tr>
                  <th className="px-4 py-2.5">Agent</th>
                  <th className="px-4 py-2.5">Research Axis</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5">Exp ID</th>
                  <th className="px-4 py-2.5">Current Hypothesis</th>
                  <th className="px-4 py-2.5">Runtime</th>
                  <th className="px-4 py-2.5">Last Event</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1f2937]">
                {runtime.agents.map((a) => (
                  <tr key={a.agent_id} className="hover:bg-[#141b26]">
                    <td className="px-4 py-3 font-medium mono text-slate-100 whitespace-nowrap">{a.agent_id}</td>
                    <td className="px-4 py-3 text-slate-300 whitespace-nowrap">{a.axis}</td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      <div className="flex items-center gap-1.5">
                        <StatusBadge status={a.status} />
                        {a.stale_heartbeat && <span className="text-[10px] text-amber-400 mono">(stale)</span>}
                      </div>
                    </td>
                    <td className="px-4 py-3 mono text-sky-300 whitespace-nowrap">{a.current_exp_id || "—"}</td>
                    <td className="px-4 py-3 text-slate-300 max-w-md">{a.hypothesis || "—"}</td>
                    <td className="px-4 py-3 mono text-slate-400 whitespace-nowrap">{a.runtime}</td>
                    <td className="px-4 py-3 text-slate-400 max-w-sm truncate" title={a.last_event}>{a.last_event || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Blockers / Decisions + Recent Experiments */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-400" />
              Blockers, Regressions & Decisions
            </h3>
            <button onClick={() => onNavigate("governance")} className="text-xs text-sky-400 hover:text-sky-300">Governance →</button>
          </div>
          <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
            {blockers.map((b, i) => (
              <div key={`${b.id}-${i}`} className="bg-[#141b26] border border-[#1f2937] rounded p-2.5 text-xs flex items-start justify-between gap-2">
                <div>
                  <div className="text-[10px] uppercase tracking-wider mono text-amber-300">{b.kind.replace(/_/g, " ")}</div>
                  <div className="text-slate-200 mt-0.5">{b.title}</div>
                </div>
                {b.tid && (
                  <button
                    onClick={() => onInspectTable(b.tid!, "dev")}
                    className="shrink-0 px-2 py-1 text-[11px] bg-sky-500/15 hover:bg-sky-500/25 text-sky-300 border border-sky-500/40 rounded mono"
                  >
                    Inspect {b.tid}
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-2 bg-[#0f141c] border border-[#1f2937] rounded-lg overflow-hidden">
          <div className="px-4 py-3 border-b border-[#1f2937] flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
              <Terminal className="w-4 h-4 text-indigo-400" />
              Recent Experiments & Runs
            </h3>
            <button onClick={() => onNavigate("benchmarks")} className="text-xs text-sky-400 hover:text-sky-300">
              Benchmark Observatory →
            </button>
          </div>
          <div className="overflow-x-auto max-h-80">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#111722] text-slate-400 uppercase tracking-wider text-[10px] sticky top-0">
                <tr>
                  <th className="px-3 py-2">Experiment</th>
                  <th className="px-3 py-2">Agent / Line</th>
                  <th className="px-3 py-2">Status</th>
                  <th className="px-3 py-2">Provenance</th>
                  <th className="px-3 py-2">Governance</th>
                  <th className="px-3 py-2 text-right">FINAL</th>
                  <th className="px-3 py-2 text-right">T3</th>
                  <th className="px-3 py-2 text-right">Δ</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1f2937]">
                {recent_experiments.map((e) => (
                  <tr key={e.exp_id} className="hover:bg-[#141b26]">
                    <td className="px-3 py-2 font-medium text-slate-100">
                      <div className="mono text-[11px] text-sky-300">{e.exp_id}</div>
                      <div className="text-[11px] text-slate-400 truncate max-w-[220px]">{e.label || e.hypothesis}</div>
                    </td>
                    <td className="px-3 py-2 text-slate-300 mono text-[11px]">{e.agent_id}</td>
                    <td className="px-3 py-2"><StatusBadge status={e.status} /></td>
                    <td className="px-3 py-2"><ProvenanceBadge provenance={e.provenance} /></td>
                    <td className="px-3 py-2"><GovernanceBadge stage={e.governance_stage} /></td>
                    <td className="px-3 py-2 text-right mono tabular text-slate-100">{fmtScore(e.metrics?.final)}</td>
                    <td className="px-3 py-2 text-right mono tabular text-slate-300">{fmtScore(e.metrics?.t3, 3)}</td>
                    <td className="px-3 py-2 text-right"><DeltaBadge delta={e.delta_final} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
