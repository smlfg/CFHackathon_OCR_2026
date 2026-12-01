import { useEffect, useMemo, useState } from "react";
import { Radio, ChevronDown, ChevronRight } from "lucide-react";
import { apiGet } from "../api";
import type { FeedEvent, Mode } from "../types";

interface FeedRes {
  mode: Mode;
  is_demo: boolean;
  events: FeedEvent[];
}

export function ActivityFeed({ mode, refreshKey, onInspectTable }: { mode: Mode; refreshKey: number; onInspectTable: (tid: string) => void }) {
  const [data, setData] = useState<FeedRes | null>(null);
  const [typeFilter, setTypeFilter] = useState("");
  const [agentFilter, setAgentFilter] = useState("");
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});

  useEffect(() => {
    apiGet<FeedRes>("/api/feed", mode).then(setData);
  }, [mode, refreshKey]);

  const eventTypes = useMemo(() => Array.from(new Set((data?.events || []).map((e) => e.type))), [data]);
  const agents = useMemo(() => Array.from(new Set((data?.events || []).map((e) => e.agent_id))), [data]);

  const filtered = (data?.events || []).filter((e) => {
    if (typeFilter && e.type !== typeFilter) return false;
    if (agentFilter && e.agent_id !== agentFilter) return false;
    return true;
  });

  const typeTone = (t: string) => {
    if (t.includes("accepted") || t.includes("updated")) return "text-emerald-300 bg-emerald-950/60 border-emerald-700/50";
    if (t.includes("rejected") || t.includes("regression")) return "text-rose-300 bg-rose-950/60 border-rose-700/50";
    if (t.includes("adr") || t.includes("promotion")) return "text-violet-300 bg-violet-950/60 border-violet-700/50";
    if (t.includes("started") || t.includes("patch")) return "text-sky-300 bg-sky-950/60 border-sky-700/50";
    return "text-indigo-300 bg-indigo-950/60 border-indigo-700/50";
  };

  return (
    <div className="space-y-4">
      <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Radio className="w-4 h-4 text-sky-400" />
          <h2 className="text-sm font-semibold text-slate-100">Structured Research Event Feed</h2>
          <span className="text-xs text-slate-400">({filtered.length} source-backed events; no Chain-of-Thought noise)</span>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="bg-[#090c10] border border-[#2a3649] rounded px-2.5 py-1 mono text-slate-200">
            <option value="">All event types</option>
            {eventTypes.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <select value={agentFilter} onChange={(e) => setAgentFilter(e.target.value)} className="bg-[#090c10] border border-[#2a3649] rounded px-2.5 py-1 mono text-slate-200">
            <option value="">All agents</option>
            {agents.map((a) => <option key={a} value={a}>{a}</option>)}
          </select>
        </div>
      </div>

      <div className="space-y-2">
        {filtered.map((ev) => {
          const isOpen = !!expanded[ev.event_id];
          return (
            <div key={ev.event_id} className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-3 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 flex-wrap">
                  <button
                    onClick={() => setExpanded((p) => ({ ...p, [ev.event_id]: !p[ev.event_id] }))}
                    className="text-slate-400 hover:text-slate-200"
                  >
                    {isOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
                  </button>
                  <span className={`px-2 py-0.5 text-[10px] mono uppercase rounded border ${typeTone(ev.type)}`}>{ev.type}</span>
                  <span className="mono text-sky-300 font-medium">{ev.agent_id}</span>
                  {ev.exp_id && <span className="mono text-slate-400">[{ev.exp_id}]</span>}
                  <span className="text-slate-100 font-medium">{ev.summary}</span>
                </div>
                <div className="flex items-center gap-2 mono text-[11px] text-slate-500">
                  <span>{ev.source}</span>
                  <span>{ev.ts || "—"}</span>
                </div>
              </div>
              {ev.rationale && <div className="mt-1.5 pl-6 text-slate-300">{ev.rationale}</div>}
              {(ev.tids?.length > 0 || ev.error_classes?.length > 0) && (
                <div className="mt-2 pl-6 flex flex-wrap gap-1.5">
                  {ev.error_classes?.map((ec) => (
                    <span key={ec} className="px-1.5 py-0.5 text-[10px] mono rounded bg-slate-800 text-slate-300">{ec}</span>
                  ))}
                  {ev.tids?.map((tid) => (
                    <button key={tid} onClick={() => onInspectTable(tid)} className="px-1.5 py-0.5 text-[10px] mono rounded bg-sky-500/15 text-sky-300 border border-sky-500/40">
                      Inspect {tid}
                    </button>
                  ))}
                </div>
              )}
              {isOpen && ev.payload && (
                <pre className="mt-2 ml-6 p-2.5 rounded bg-[#090c10] border border-[#1f2937] text-[11px] mono text-slate-300 overflow-x-auto">
                  {JSON.stringify(ev.payload, null, 2)}
                </pre>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
