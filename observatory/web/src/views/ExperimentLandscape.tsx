import { useMemo, useState } from "react";
import { Background, Controls, MiniMap, ReactFlow, type Edge, type Node, Handle, Position } from "@xyflow/react";
import { GitBranch, Clock, Users, X, ExternalLink } from "lucide-react";
import type { AgentInfo, Experiment } from "../types";
import { DeltaBadge, fmtScore, GovernanceBadge, ProvenanceBadge, StatusBadge } from "../components/Badges";

interface Props {
  experiments: Experiment[];
  edges: Array<{ source: string; target: string; kind: string }>;
  agents: AgentInfo[];
  onOpenErrorExplorer: (candidateId: string, dataset: string) => void;
}

function ExpNode({ data }: { data: { exp: Experiment; selected: boolean } }) {
  const e = data.exp;
  const borderCls =
    e.status === "verified"
      ? "border-emerald-500/70"
      : e.status === "running"
      ? "border-sky-500/70"
      : e.status === "failed"
      ? "border-rose-500/60"
      : "border-[#2a3649]";
  return (
    <div className={`w-64 rounded-lg bg-[#0f141c] border ${data.selected ? "ring-2 ring-sky-400" : ""} ${borderCls} p-3 shadow-lg text-left`}>
      <Handle type="target" position={Position.Left} className="!bg-slate-500 !w-2 !h-2" />
      <div className="flex items-center justify-between gap-1">
        <span className="mono text-[11px] font-semibold text-sky-300 truncate">{e.exp_id}</span>
        <StatusBadge status={e.status} />
      </div>
      <div className="mt-1 text-[11px] text-slate-400 mono truncate">{e.agent_id} · {e.component || "—"}</div>
      <div className="mt-1.5 text-xs text-slate-200 line-clamp-2">{e.hypothesis || e.label}</div>
      <div className="mt-2 flex items-center justify-between text-xs border-t border-[#1f2937] pt-1.5">
        <span className="mono text-slate-100">FINAL {fmtScore(e.metrics?.final)}</span>
        <DeltaBadge delta={e.delta_final} />
      </div>
      <div className="mt-1.5 flex flex-wrap gap-1">
        {e.adr_id && <span className="px-1.5 py-0.5 text-[10px] mono rounded bg-violet-950/60 text-violet-300 border border-violet-700/50">{e.adr_id}</span>}
        {(e.error_classes || []).slice(0, 2).map((ec) => (
          <span key={ec} className="px-1.5 py-0.5 text-[10px] mono rounded bg-slate-800 text-slate-300">{ec}</span>
        ))}
      </div>
      <Handle type="source" position={Position.Right} className="!bg-slate-500 !w-2 !h-2" />
    </div>
  );
}

const NODE_TYPES = { expNode: ExpNode };

export function ExperimentLandscape({ experiments, edges, agents, onOpenErrorExplorer }: Props) {
  const [view, setView] = useState<"graph" | "timeline" | "agents">("graph");
  const [selectedExp, setSelectedExp] = useState<Experiment | null>(experiments[0] || null);

  const { flowNodes, flowEdges } = useMemo(() => {
    // Simple deterministic DAG layering by parent depth
    const byId = new Map(experiments.map((e) => [e.exp_id, e]));
    const depth = new Map<string, number>();
    const getDepth = (id: string, seen = new Set<string>()): number => {
      if (depth.has(id)) return depth.get(id)!;
      if (seen.has(id)) return 0;
      seen.add(id);
      const e = byId.get(id);
      const pid = e?.parent_exp_id || e?.baseline_exp_id;
      const d = pid && byId.has(pid) ? getDepth(pid, seen) + 1 : 0;
      depth.set(id, d);
      return d;
    };
    experiments.forEach((e) => getDepth(e.exp_id));

    const layerRows = new Map<number, number>();
    const fNodes: Node[] = experiments.slice(0, 36).map((e) => {
      const d = depth.get(e.exp_id) || 0;
      const row = layerRows.get(d) || 0;
      layerRows.set(d, row + 1);
      return {
        id: e.exp_id,
        type: "expNode",
        position: { x: d * 320, y: row * 175 },
        data: { exp: e, selected: selectedExp?.exp_id === e.exp_id },
      };
    });

    const nodeIds = new Set(fNodes.map((n) => n.id));
    const fEdges: Edge[] = edges
      .filter((ed) => nodeIds.has(ed.source) && nodeIds.has(ed.target))
      .map((ed, i) => ({
        id: `e-${i}-${ed.source}-${ed.target}`,
        source: ed.source,
        target: ed.target,
        animated: false,
        style: { stroke: ed.kind === "lineage" ? "#38bdf8" : "#475569", strokeWidth: 1.5 },
      }));

    return { flowNodes: fNodes, flowEdges: fEdges };
  }, [experiments, edges, selectedExp]);

  const byAgent = useMemo(() => {
    const m = new Map<string, Experiment[]>();
    for (const e of experiments) {
      const k = e.agent_id || "unknown";
      m.set(k, [...(m.get(k) || []), e]);
    }
    return Array.from(m.entries());
  }, [experiments]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 bg-[#0f141c] border border-[#1f2937] rounded-lg px-4 py-3">
        <div>
          <h2 className="text-sm font-semibold text-slate-100">Experiment Landscape</h2>
          <p className="text-xs text-slate-400">Parallel hypotheses, lineage from baselines, verified gains vs. rejected branches.</p>
        </div>
        <div className="flex items-center gap-1 bg-[#090c10] p-1 rounded border border-[#1f2937]">
          <button
            onClick={() => setView("graph")}
            className={`px-3 py-1.5 text-xs rounded flex items-center gap-1.5 ${view === "graph" ? "bg-[#1c2636] text-sky-300" : "text-slate-400 hover:text-slate-200"}`}
          >
            <GitBranch className="w-3.5 h-3.5" /> Experiment Graph
          </button>
          <button
            onClick={() => setView("timeline")}
            className={`px-3 py-1.5 text-xs rounded flex items-center gap-1.5 ${view === "timeline" ? "bg-[#1c2636] text-sky-300" : "text-slate-400 hover:text-slate-200"}`}
          >
            <Clock className="w-3.5 h-3.5" /> Timeline
          </button>
          <button
            onClick={() => setView("agents")}
            className={`px-3 py-1.5 text-xs rounded flex items-center gap-1.5 ${view === "agents" ? "bg-[#1c2636] text-sky-300" : "text-slate-400 hover:text-slate-200"}`}
          >
            <Users className="w-3.5 h-3.5" /> Agent Lanes
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div className="xl:col-span-2 bg-[#0f141c] border border-[#1f2937] rounded-lg overflow-hidden">
          {view === "graph" && (
            <div className="h-[600px] w-full">
              <ReactFlow
                nodes={flowNodes}
                edges={flowEdges}
                nodeTypes={NODE_TYPES}
                onNodeClick={(_, node) => {
                  const found = experiments.find((x) => x.exp_id === node.id);
                  if (found) setSelectedExp(found);
                }}
                fitView
                proOptions={{ hideAttribution: true }}
              >
                <Background color="#1e293b" gap={20} />
                <Controls />
                <MiniMap nodeColor={() => "#38bdf8"} maskColor="rgba(9,12,16,0.75)" />
              </ReactFlow>
            </div>
          )}

          {view === "timeline" && (
            <div className="p-4 space-y-2 max-h-[600px] overflow-y-auto">
              {[...experiments]
                .sort((a, b) => (b.created_at || "").localeCompare(a.created_at || ""))
                .map((e) => (
                  <button
                    key={e.exp_id}
                    onClick={() => setSelectedExp(e)}
                    className={`w-full text-left p-3 rounded border transition ${selectedExp?.exp_id === e.exp_id ? "bg-[#162030] border-sky-500/60" : "bg-[#111722] border-[#1f2937] hover:border-slate-600"}`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="mono text-xs text-sky-300 font-semibold">{e.exp_id}</span>
                        <StatusBadge status={e.status} />
                        <GovernanceBadge stage={e.governance_stage} />
                      </div>
                      <span className="mono text-[11px] text-slate-400">{e.created_at || "—"}</span>
                    </div>
                    <div className="mt-1 text-xs text-slate-200">{e.hypothesis || e.label}</div>
                    <div className="mt-1.5 flex items-center gap-4 text-[11px] mono text-slate-400">
                      <span>agent: {e.agent_id}</span>
                      <span>FINAL: <b className="text-slate-100">{fmtScore(e.metrics?.final)}</b></span>
                      <span>Δ: <DeltaBadge delta={e.delta_final} /></span>
                    </div>
                  </button>
                ))}
            </div>
          )}

          {view === "agents" && (
            <div className="p-4 grid grid-cols-1 md:grid-cols-2 gap-3 max-h-[600px] overflow-y-auto">
              {byAgent.map(([aid, list]) => {
                const liveAgent = agents.find((a) => a.agent_id === aid);
                const anyGain = list.some((x) => (x.delta_final || 0) > 0 && x.status !== "failed");
                return (
                  <div key={aid} className="bg-[#111722] border border-[#1f2937] rounded-lg p-3 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="mono text-xs font-semibold text-slate-100">{aid}</span>
                      <div className="flex items-center gap-1.5">
                        {!anyGain && list.length > 0 && (
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-amber-950/60 text-amber-300 border border-amber-700/50">No net gain yet</span>
                        )}
                        {liveAgent && <StatusBadge status={liveAgent.status} />}
                      </div>
                    </div>
                    <div className="space-y-1.5">
                      {list.map((e) => (
                        <button
                          key={e.exp_id}
                          onClick={() => setSelectedExp(e)}
                          className={`w-full text-left p-2 rounded border text-xs ${selectedExp?.exp_id === e.exp_id ? "bg-[#1a2538] border-sky-500/60" : "bg-[#0c1118] border-[#1f2937]"}`}
                        >
                          <div className="flex items-center justify-between">
                            <span className="mono text-sky-300">{e.exp_id}</span>
                            <div className="flex items-center gap-2">
                              <DeltaBadge delta={e.delta_final} />
                              <StatusBadge status={e.status} />
                            </div>
                          </div>
                          <div className="mt-1 text-slate-300 truncate">{e.hypothesis || e.label}</div>
                        </button>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Inspector Drawer */}
        <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4 space-y-4">
          {selectedExp ? (
            <>
              <div className="flex items-start justify-between gap-2 border-b border-[#1f2937] pb-3">
                <div>
                  <div className="mono text-sm font-semibold text-sky-300">{selectedExp.exp_id}</div>
                  <div className="text-xs text-slate-400 mt-0.5">{selectedExp.agent_id} · {selectedExp.line || "—"}</div>
                </div>
                <button onClick={() => setSelectedExp(null)} className="text-slate-500 hover:text-slate-300">
                  <X className="w-4 h-4" />
                </button>
              </div>
              <div className="flex flex-wrap gap-1.5">
                <StatusBadge status={selectedExp.status} />
                <ProvenanceBadge provenance={selectedExp.provenance} />
                <GovernanceBadge stage={selectedExp.governance_stage} />
                {selectedExp.adr_id && <span className="px-2 py-0.5 text-[11px] mono rounded bg-violet-950/60 text-violet-300 border border-violet-700/50">{selectedExp.adr_id}</span>}
              </div>
              <div>
                <div className="text-[10px] uppercase tracking-wider text-slate-400">Hypothesis</div>
                <div className="text-xs text-slate-200 mt-1">{selectedExp.hypothesis || selectedExp.label || "—"}</div>
              </div>
              <div className="grid grid-cols-2 gap-2 text-xs bg-[#111722] p-2.5 rounded border border-[#1f2937]">
                <div><span className="text-slate-400">Baseline:</span> <span className="mono text-slate-200">{selectedExp.baseline_exp_id || "—"}</span></div>
                <div><span className="text-slate-400">Component:</span> <span className="mono text-slate-200 break-all">{selectedExp.component || "—"}</span></div>
                <div><span className="text-slate-400">FINAL:</span> <span className="mono text-slate-100 font-semibold">{fmtScore(selectedExp.metrics?.final)}</span></div>
                <div><span className="text-slate-400">Delta:</span> <DeltaBadge delta={selectedExp.delta_final} /></div>
                <div><span className="text-slate-400">TEDS_w:</span> <span className="mono">{fmtScore(selectedExp.metrics?.teds_w)}</span></div>
                <div><span className="text-slate-400">QA / T3:</span> <span className="mono">{fmtScore(selectedExp.metrics?.qa, 3)} / {fmtScore(selectedExp.metrics?.t3, 3)}</span></div>
              </div>
              {selectedExp.failure_reason && (
                <div className="p-2.5 rounded bg-rose-950/30 border border-rose-800/50 text-xs text-rose-200">
                  <b>Failure / Rejection note:</b> {selectedExp.failure_reason}
                </div>
              )}
              {selectedExp.patch_diff && (
                <div>
                  <div className="text-[10px] uppercase tracking-wider text-slate-400 mb-1">Patch Diff</div>
                  <pre className="p-2.5 rounded bg-[#090c10] border border-[#1f2937] text-[11px] mono text-slate-300 overflow-x-auto max-h-44">{selectedExp.patch_diff}</pre>
                </div>
              )}
              {selectedExp.pred_dir && (
                <button
                  onClick={() => onOpenErrorExplorer(selectedExp.exp_id.startsWith("exp-") ? selectedExp.exp_id : (selectedExp.pred_dir!.split("/").pop() || ""), selectedExp.dataset === "val96" ? "val96" : "dev")}
                  className="w-full py-2 px-3 rounded bg-sky-500/15 hover:bg-sky-500/25 border border-sky-500/40 text-sky-300 text-xs font-medium flex items-center justify-center gap-1.5"
                >
                  <ExternalLink className="w-3.5 h-3.5" /> Inspect Predictions in Visual Error Explorer
                </button>
              )}
            </>
          ) : (
            <div className="text-xs text-slate-400 py-10 text-center">Click an experiment node to inspect hypothesis, diff, and metrics.</div>
          )}
        </div>
      </div>
    </div>
  );
}
