import { useEffect, useMemo, useState } from "react";
import { Background, Controls, ReactFlow, type Edge, type Node } from "@xyflow/react";
import { Network } from "lucide-react";
import { apiGet } from "../api";
import type { Mode } from "../types";
import { DeltaBadge, ProvenanceBadge, StatusBadge } from "../components/Badges";

interface KnowledgeRes {
  mode: Mode;
  is_demo: boolean;
  nodes: Array<{ id: string; kind: string; label: string; meta: Record<string, any> }>;
  edges: Array<{ id: string; source: string; target: string; relation: string }>;
  dossiers: Record<string, {
    error_class: string;
    definition: string;
    cost: string;
    typical_slice: string;
    examples: string[];
    investigators: string[];
    tested_hypotheses: Array<{ exp_id: string; agent_id: string; hypothesis: string; status: string }>;
    failed_approaches: Array<{ exp_id: string; agent_id: string; hypothesis: string; delta_final: number | null; reason: string }>;
    working_fixes: Array<{ exp_id: string; agent_id: string; component: string; dataset: string; provenance: string; delta_final: number | null; integrated: boolean }>;
    integrated_in_shared_baseline: boolean;
  }>;
}

const KIND_COL: Record<string, { x: number; border: string; badge: string }> = {
  error_class: { x: 0, border: "#f43f5e", badge: "Error Class" },
  hypothesis: { x: 260, border: "#38bdf8", badge: "Hypothesis" },
  experiment: { x: 520, border: "#818cf8", badge: "Experiment" },
  patch: { x: 780, border: "#f59e0b", badge: "Patch" },
  benchmark: { x: 1040, border: "#10b981", badge: "Benchmark" },
  adr: { x: 780, border: "#a78bfa", badge: "ADR" },
  baseline: { x: 1300, border: "#34d399", badge: "Baseline" },
};

export function KnowledgeGraph({ mode }: { mode: Mode }) {
  const [data, setData] = useState<KnowledgeRes | null>(null);
  const [selectedError, setSelectedError] = useState<string>("");

  useEffect(() => {
    apiGet<KnowledgeRes>("/api/knowledge", mode).then((d) => {
      setData(d);
      const keys = Object.keys(d.dossiers);
      if (keys.length > 0 && !selectedError) {
        setSelectedError(keys.includes("collapsed-header-row") ? "collapsed-header-row" : keys[0]);
      }
    });
  }, [mode]);

  const { flowNodes, flowEdges } = useMemo(() => {
    if (!data) return { flowNodes: [] as Node[], flowEdges: [] as Edge[] };
    const connected = new Set<string>();
    if (selectedError) {
      const rootId = `err:${selectedError}`;
      connected.add(rootId);
      // 2-hop neighborhood highlight from selected error class
      for (let hop = 0; hop < 3; hop++) {
        for (const e of data.edges) {
          if (connected.has(e.source)) connected.add(e.target);
        }
      }
    }

    const rowCounter: Record<string, number> = {};
    const fNodes: Node[] = data.nodes.slice(0, 60).map((n) => {
      const cfg = KIND_COL[n.kind] || { x: 500, border: "#64748b", badge: n.kind };
      const colKey = `${cfg.x}`;
      const r = rowCounter[colKey] || 0;
      rowCounter[colKey] = r + 1;
      const inFocus = !selectedError || connected.has(n.id);
      return {
        id: n.id,
        position: { x: cfg.x, y: r * 88 },
        data: { label: `${cfg.badge}: ${n.label}` },
        style: {
          background: "#0f141c",
          color: "#e5ecf4",
          border: `1px solid ${cfg.border}`,
          borderRadius: 8,
          fontSize: 11,
          width: 220,
          opacity: inFocus ? 1 : 0.25,
          padding: "8px 10px",
          fontFamily: "ui-monospace, monospace",
        },
      };
    });

    const nodeIds = new Set(fNodes.map((n) => n.id));
    const fEdges: Edge[] = data.edges
      .filter((e) => nodeIds.has(e.source) && nodeIds.has(e.target))
      .map((e) => ({
        id: e.id,
        source: e.source,
        target: e.target,
        label: e.relation,
        labelStyle: { fill: "#64748b", fontSize: 9 },
        style: {
          stroke: !selectedError || (connected.has(e.source) && connected.has(e.target)) ? "#38bdf8" : "#1e293b",
          opacity: !selectedError || (connected.has(e.source) && connected.has(e.target)) ? 0.9 : 0.2,
        },
      }));

    return { flowNodes: fNodes, flowEdges: fEdges };
  }, [data, selectedError]);

  if (!data) {
    return <div className="p-8 text-slate-400 mono text-sm">Loading research knowledge graph…</div>;
  }

  const dossier = selectedError ? data.dossiers[selectedError] : null;

  return (
    <div className="space-y-4">
      <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Network className="w-4 h-4 text-sky-400" />
          <h2 className="text-sm font-semibold text-slate-100">Research Knowledge Graph</h2>
          <span className="text-xs text-slate-400">({data.nodes.length} artifact-verified nodes · {data.edges.length} explicit edges)</span>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {Object.keys(data.dossiers).map((ec) => (
            <button
              key={ec}
              onClick={() => setSelectedError(ec)}
              className={`px-2 py-1 text-[11px] mono rounded border ${selectedError === ec ? "bg-rose-500/20 text-rose-200 border-rose-500/60" : "bg-[#090c10] text-slate-400 border-[#1f2937] hover:text-slate-200"}`}
            >
              {ec}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div className="xl:col-span-2 bg-[#0f141c] border border-[#1f2937] rounded-lg h-[560px] overflow-hidden">
          <ReactFlow
            nodes={flowNodes}
            edges={flowEdges}
            onNodeClick={(_, node) => {
              if (node.id.startsWith("err:")) {
                setSelectedError(node.id.slice(4));
              }
            }}
            fitView
            proOptions={{ hideAttribution: true }}
          >
            <Background color="#1e293b" gap={20} />
            <Controls />
          </ReactFlow>
        </div>

        {/* Error Class Investigation Dossier */}
        <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4 space-y-4 overflow-y-auto max-h-[560px]">
          {dossier ? (
            <>
              <div className="border-b border-[#1f2937] pb-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="mono text-sm font-semibold text-rose-300">{dossier.error_class}</span>
                  <span className={`text-[10px] mono px-2 py-0.5 rounded border ${dossier.integrated_in_shared_baseline ? "bg-emerald-950/60 text-emerald-300 border-emerald-700/50" : "bg-amber-950/60 text-amber-300 border-amber-700/50"}`}>
                    {dossier.integrated_in_shared_baseline ? "Integrated in Shared Baseline" : "Not yet in Shared Baseline"}
                  </span>
                </div>
                <p className="text-xs text-slate-300 mt-1">{dossier.definition}</p>
                <div className="mt-1.5 text-[11px] mono text-slate-400">
                  Cost: {dossier.cost || "—"} · Slice: {dossier.typical_slice || "—"}
                </div>
              </div>

              <div>
                <div className="text-[10px] uppercase tracking-wider text-slate-400">Investigating Agents</div>
                <div className="mt-1 flex flex-wrap gap-1.5">
                  {dossier.investigators.length > 0 ? dossier.investigators.map((a) => (
                    <span key={a} className="px-2 py-0.5 text-[11px] mono rounded bg-sky-950/50 text-sky-300 border border-sky-800/60">{a}</span>
                  )) : <span className="text-xs text-slate-500">None logged in structured experiments yet.</span>}
                </div>
              </div>

              <div>
                <div className="text-[10px] uppercase tracking-wider text-slate-400">Tested Hypotheses ({dossier.tested_hypotheses.length})</div>
                <div className="mt-1 space-y-1.5">
                  {dossier.tested_hypotheses.length > 0 ? dossier.tested_hypotheses.map((h) => (
                    <div key={h.exp_id} className="p-2 rounded bg-[#111722] border border-[#1f2937] text-xs">
                      <div className="flex justify-between items-center">
                        <span className="mono text-sky-300">{h.exp_id} ({h.agent_id})</span>
                        <StatusBadge status={h.status} />
                      </div>
                      <div className="mt-1 text-slate-300">{h.hypothesis}</div>
                    </div>
                  )) : <div className="text-xs text-slate-500">No tested hypotheses recorded.</div>}
                </div>
              </div>

              <div>
                <div className="text-[10px] uppercase tracking-wider text-rose-400">Failed / Rejected Approaches ({dossier.failed_approaches.length})</div>
                <div className="mt-1 space-y-1.5">
                  {dossier.failed_approaches.length > 0 ? dossier.failed_approaches.map((f) => (
                    <div key={f.exp_id} className="p-2 rounded bg-rose-950/20 border border-rose-900/40 text-xs">
                      <div className="flex justify-between mono">
                        <span className="text-rose-300">{f.exp_id}</span>
                        <DeltaBadge delta={f.delta_final} />
                      </div>
                      <div className="text-slate-300 mt-0.5">{f.reason}</div>
                    </div>
                  )) : <div className="text-xs text-slate-500">None recorded.</div>}
                </div>
              </div>

              <div>
                <div className="text-[10px] uppercase tracking-wider text-emerald-400">Working Fixes & Datasets ({dossier.working_fixes.length})</div>
                <div className="mt-1 space-y-1.5">
                  {dossier.working_fixes.length > 0 ? dossier.working_fixes.map((w, i) => (
                    <div key={`${w.exp_id}-${i}`} className="p-2 rounded bg-emerald-950/20 border border-emerald-900/40 text-xs">
                      <div className="flex justify-between items-center">
                        <span className="mono text-emerald-300">{w.exp_id}</span>
                        <DeltaBadge delta={w.delta_final} />
                      </div>
                      <div className="mt-1 flex items-center gap-1.5 flex-wrap">
                        <span className="mono text-[11px] text-slate-300">{w.component}</span>
                        <ProvenanceBadge provenance={w.provenance} />
                      </div>
                    </div>
                  )) : <div className="text-xs text-slate-500">No verified fixes yet.</div>}
                </div>
              </div>
            </>
          ) : (
            <div className="text-xs text-slate-500">Select an error class node to inspect its dossier.</div>
          )}
        </div>
      </div>
    </div>
  );
}
