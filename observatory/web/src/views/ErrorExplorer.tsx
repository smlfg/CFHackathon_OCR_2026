import { useEffect, useMemo, useState } from "react";
import { Eye, Layers, ZoomIn, ZoomOut, AlertCircle, CheckCircle2, Info } from "lucide-react";
import { apiGet } from "../api";
import type { ErrorInspectResponse, Mode, TableCell } from "../types";
import { DeltaBadge, fmtScore, StatusBadge } from "../components/Badges";

interface ErrorListItem {
  tid: string;
  tier: string;
  style: string;
  teds: number;
  teds_s: number;
  cell_f1: number;
  qa_ok: number;
  qa_n: number;
  baseline_teds: number | null;
  delta_teds: number | null;
  regression: boolean;
  error_tags: string[];
  gt_shape: [number, number];
  pred_shape: [number, number];
}

interface ErrorListRes {
  mode: Mode;
  is_demo: boolean;
  dataset: string;
  candidate: string;
  baseline: string | null;
  items: ErrorListItem[];
  available_sets: Array<{ id: string; label: string; kind: string }>;
}

interface Props {
  mode: Mode;
  initialDataset?: string;
  initialTid?: string;
  initialCandidate?: string;
  initialBaseline?: string;
}

const HIGHLIGHT_LAYERS = [
  { key: "text", label: "Chars & Numbers", flags: ["text_error", "number_format", "dash_only"], color: "bg-amber-500/20 border-amber-400/70" },
  { key: "shift", label: "Row/Col Shift", flags: ["alignment_shift"], color: "bg-orange-500/25 border-orange-400/80" },
  { key: "span", label: "Row/Colspan", flags: ["span_error"], color: "bg-violet-500/25 border-violet-400/80" },
  { key: "header", label: "Collapsed Header", flags: ["collapsed_header"], color: "bg-cyan-500/25 border-cyan-400/80" },
  { key: "empty", label: "Empty / Missing", flags: ["empty_cell", "missing_cell"], color: "bg-slate-600/35 border-slate-400/70" },
  { key: "regression", label: "Regressions", flags: ["regression"], color: "bg-rose-500/30 border-rose-400" },
];

function renderCellsToRows(cells: TableCell[]): Map<number, TableCell[]> {
  const m = new Map<number, TableCell[]>();
  for (const c of cells) {
    m.set(c.r, [...(m.get(c.r) || []), c]);
  }
  for (const [k, row] of m.entries()) {
    m.set(k, row.sort((a, b) => a.c - b.c));
  }
  return m;
}

export function ErrorExplorer({ mode, initialDataset = "dev", initialTid = "table_016", initialCandidate, initialBaseline }: Props) {
  const [dataset, setDataset] = useState(initialDataset);
  const [candidate, setCandidate] = useState(initialCandidate || "");
  const [baseline, setBaseline] = useState(initialBaseline || "");
  const [tier, setTier] = useState("");
  const [style, setStyle] = useState("");
  const [errorClass, setErrorClass] = useState("");
  const [regressionsOnly, setRegressionsOnly] = useState(false);

  const [listData, setListData] = useState<ErrorListRes | null>(null);
  const [tid, setTid] = useState(initialTid);
  const [inspect, setInspect] = useState<ErrorInspectResponse | null>(null);
  const [rightTab, setRightTab] = useState<"gt" | "baseline" | "qa">("gt");
  const [zoom, setZoom] = useState<"fit" | "100" | "150">("fit");
  const [selectedCell, setSelectedCell] = useState<TableCell | null>(null);
  const [activeLayers, setActiveLayers] = useState<Record<string, boolean>>({
    text: true, shift: true, span: true, header: true, empty: true, regression: true,
  });

  useEffect(() => {
    if (initialDataset) setDataset(initialDataset);
    if (initialTid) setTid(initialTid);
    if (initialCandidate !== undefined) setCandidate(initialCandidate);
    if (initialBaseline !== undefined) setBaseline(initialBaseline);
  }, [initialDataset, initialTid, initialCandidate, initialBaseline]);

  useEffect(() => {
    const qs = new URLSearchParams({ dataset });
    if (candidate) qs.set("candidate", candidate);
    if (baseline) qs.set("baseline", baseline);
    if (tier) qs.set("tier", tier);
    if (style) qs.set("style", style);
    if (errorClass) qs.set("error_class", errorClass);
    if (regressionsOnly) qs.set("regressions_only", "true");
    apiGet<ErrorListRes>(`/api/errors/list?${qs.toString()}`, mode).then((d) => {
      setListData(d);
      if (!candidate && d.candidate) setCandidate(d.candidate);
      if (!baseline && d.baseline) setBaseline(d.baseline);
      if (d.items.length > 0 && !d.items.some((x) => x.tid === tid)) {
        setTid(d.items[0].tid);
      }
    });
  }, [mode, dataset, candidate, baseline, tier, style, errorClass, regressionsOnly]);

  useEffect(() => {
    if (!tid || !candidate) return;
    const qs = new URLSearchParams({ dataset, tid, candidate });
    if (baseline) qs.set("baseline", baseline);
    apiGet<ErrorInspectResponse>(`/api/errors/inspect?${qs.toString()}`, mode)
      .then((d) => {
        setInspect(d);
        setSelectedCell(d.candidate.cells.find((c) => c.status === "bad") || d.candidate.cells[0] || null);
      })
      .catch(() => setInspect(null));
  }, [mode, dataset, tid, candidate, baseline]);

  const activeFlagSet = useMemo(() => {
    const s = new Set<string>();
    for (const layer of HIGHLIGHT_LAYERS) {
      if (activeLayers[layer.key]) layer.flags.forEach((f) => s.add(f));
    }
    return s;
  }, [activeLayers]);

  const cellHighlightClass = (cell: TableCell) => {
    const visibleFlags = cell.flags.filter((f) => activeFlagSet.has(f));
    if (visibleFlags.includes("regression")) return "bg-rose-500/25 border-rose-400 text-rose-100";
    if (visibleFlags.includes("alignment_shift")) return "bg-orange-500/25 border-orange-400 text-orange-100";
    if (visibleFlags.includes("span_error")) return "bg-violet-500/25 border-violet-400 text-violet-100";
    if (visibleFlags.includes("collapsed_header")) return "bg-cyan-500/25 border-cyan-400 text-cyan-100";
    if (visibleFlags.some((f) => ["text_error", "number_format", "dash_only"].includes(f))) {
      return "bg-amber-500/20 border-amber-400/80 text-amber-100";
    }
    if (visibleFlags.some((f) => ["empty_cell", "missing_cell"].includes(f))) {
      return "bg-slate-700/40 border-slate-500 text-slate-300";
    }
    if (cell.flags.includes("fixed")) return "bg-emerald-500/15 border-emerald-500/50 text-emerald-100";
    return "bg-[#0d1219] border-[#1f2937] text-slate-200";
  };

  const renderGridTable = (cells: TableCell[], interactive: boolean) => {
    const rows = renderCellsToRows(cells);
    const rKeys = Array.from(rows.keys()).sort((a, b) => a - b);
    return (
      <table className="border-collapse w-full text-[11px] mono">
        <tbody>
          {rKeys.map((rk) => (
            <tr key={rk}>
              {rows.get(rk)!.map((cell, idx) => {
                const isSel = interactive && selectedCell && selectedCell.r === cell.r && selectedCell.c === cell.c;
                const cls = interactive ? cellHighlightClass(cell) : "bg-[#0d1219] border-[#1f2937] text-slate-200";
                const spanOutline = cell.rs > 1 || cell.cs > 1 ? "outline outline-1 outline-dashed outline-sky-400/60" : "";
                return (
                  <td
                    key={`${rk}-${cell.c}-${idx}`}
                    rowSpan={cell.rs}
                    colSpan={cell.cs}
                    onClick={() => interactive && setSelectedCell(cell)}
                    className={`border px-2 py-1 align-middle transition ${cls} ${spanOutline} ${interactive ? "cursor-pointer hover:brightness-125" : ""} ${isSel ? "ring-2 ring-sky-400 z-10 relative" : ""}`}
                    title={cell.flags.length ? `${cell.flags.join(", ")} | GT: ${cell.gt_text ?? "—"}` : undefined}
                  >
                    <div className="flex items-center justify-between gap-1">
                      <span className={cell.text ? "" : "text-slate-600 italic"}>{cell.text || "∅"}</span>
                      {(cell.rs > 1 || cell.cs > 1) && (
                        <span className="text-[9px] text-sky-400/90 shrink-0">
                          {cell.rs > 1 ? `r${cell.rs}` : ""}{cell.cs > 1 ? `c${cell.cs}` : ""}
                        </span>
                      )}
                    </div>
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    );
  };

  return (
    <div className="space-y-4">
      {/* Filter Toolbar */}
      <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-3 space-y-3">
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="text-slate-400 font-medium flex items-center gap-1 mr-1"><Eye className="w-3.5 h-3.5 text-sky-400" /> Filters:</span>
          <select value={dataset} onChange={(e) => { setDataset(e.target.value); setCandidate(""); setBaseline(""); }} className="bg-[#090c10] border border-[#2a3649] rounded px-2 py-1 mono text-slate-200">
            <option value="dev">dev (24)</option>
            {!mode || mode === "live" ? <option value="val96">val96 (96)</option> : null}
          </select>
          <select value={candidate} onChange={(e) => setCandidate(e.target.value)} className="bg-[#090c10] border border-[#2a3649] rounded px-2 py-1 mono text-sky-300">
            {(listData?.available_sets || []).map((s) => (
              <option key={s.id} value={s.id}>Cand: {s.label}</option>
            ))}
          </select>
          <select value={baseline} onChange={(e) => setBaseline(e.target.value)} className="bg-[#090c10] border border-[#2a3649] rounded px-2 py-1 mono text-slate-300">
            <option value="">No Baseline Diff</option>
            {(listData?.available_sets || []).map((s) => (
              <option key={s.id} value={s.id}>Base: {s.label}</option>
            ))}
          </select>
          <select value={tier} onChange={(e) => setTier(e.target.value)} className="bg-[#090c10] border border-[#2a3649] rounded px-2 py-1 mono text-slate-200">
            <option value="">All Tiers</option>
            {["T0", "T1", "T2", "T3"].map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
          <select value={style} onChange={(e) => setStyle(e.target.value)} className="bg-[#090c10] border border-[#2a3649] rounded px-2 py-1 mono text-slate-200">
            <option value="">All Styles</option>
            {["grid", "hlines", "borderless"].map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <select value={errorClass} onChange={(e) => setErrorClass(e.target.value)} className="bg-[#090c10] border border-[#2a3649] rounded px-2 py-1 mono text-slate-200">
            <option value="">All Error Classes</option>
            {["unicode-dash", "split-placeholder", "illegal-numeric-colspan", "missing-corner-rowspan2", "collapsed-header-row", "number-format", "text", "empty-cell"].map((ec) => (
              <option key={ec} value={ec}>{ec}</option>
            ))}
          </select>
          <label className="inline-flex items-center gap-1.5 ml-1 text-slate-300 cursor-pointer">
            <input type="checkbox" checked={regressionsOnly} onChange={(e) => setRegressionsOnly(e.target.checked)} className="accent-rose-500" />
            <span>Regressions only</span>
          </label>
        </div>

        {/* Highlight Toggles */}
        <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-[#1f2937]">
          <span className="text-[11px] text-slate-400 flex items-center gap-1"><Layers className="w-3 h-3" /> Highlight layers:</span>
          {HIGHLIGHT_LAYERS.map((l) => (
            <button
              key={l.key}
              onClick={() => setActiveLayers((prev) => ({ ...prev, [l.key]: !prev[l.key] }))}
              className={`px-2 py-0.5 text-[11px] rounded border transition ${activeLayers[l.key] ? `${l.color} text-slate-100` : "bg-[#090c10] border-[#1f2937] text-slate-500"}`}
            >
              {l.label}
            </button>
          ))}
        </div>
      </div>

      {/* Main Split: Table Queue + 3-Pane Explorer */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
        {/* Table List */}
        <div className="xl:col-span-2 bg-[#0f141c] border border-[#1f2937] rounded-lg overflow-hidden flex flex-col max-h-[760px]">
          <div className="px-3 py-2 border-b border-[#1f2937] text-xs font-semibold text-slate-200 flex justify-between">
            <span>Tables ({listData?.items.length || 0})</span>
            <span className="text-slate-500 mono">worst 1st</span>
          </div>
          <div className="overflow-y-auto divide-y divide-[#1f2937]">
            {(listData?.items || []).map((item) => (
              <button
                key={item.tid}
                onClick={() => setTid(item.tid)}
                className={`w-full text-left px-3 py-2 text-xs transition ${tid === item.tid ? "bg-[#172334] border-l-2 border-l-sky-400" : "hover:bg-[#141b26]"}`}
              >
                <div className="flex items-center justify-between">
                  <span className="mono font-medium text-slate-100">{item.tid}</span>
                  <span className={`mono ${item.teds >= 0.9999 ? "text-emerald-400" : item.teds < 0.9 ? "text-rose-400" : "text-amber-300"}`}>
                    {item.teds.toFixed(3)}
                  </span>
                </div>
                <div className="mt-0.5 flex items-center justify-between text-[10px] text-slate-400 mono">
                  <span>{item.tier} · {item.style}</span>
                  <span>QA {item.qa_ok}/{item.qa_n}</span>
                </div>
                {item.regression && (
                  <div className="mt-1 text-[10px] mono text-rose-400">REGRESSION ({item.delta_teds?.toFixed(3)})</div>
                )}
              </button>
            ))}
          </div>
        </div>

        {/* 3-Pane Visual Stage + Detail Drawer */}
        <div className="xl:col-span-10 space-y-4">
          {inspect && (
            <>
              {/* Metrics Header */}
              <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg px-4 py-2.5 flex flex-wrap items-center justify-between gap-3 text-xs">
                <div className="flex items-center gap-3 flex-wrap">
                  <span className="mono font-semibold text-sm text-sky-300">{inspect.dataset}/{inspect.tid}</span>
                  <span className="px-2 py-0.5 rounded bg-slate-800 mono text-slate-200">{inspect.tier} · {inspect.style}</span>
                  <span className="mono text-slate-300">TEDS: <b className="text-slate-100">{fmtScore(inspect.candidate.teds)}</b></span>
                  <span className="mono text-slate-300">TEDS-S: <b className="text-slate-100">{fmtScore(inspect.candidate.teds_s)}</b></span>
                  <span className="mono text-slate-300">CellF1: <b className="text-slate-100">{fmtScore(inspect.candidate.cell_f1, 3)}</b></span>
                  <span className="mono text-slate-300">QA: <b className={inspect.candidate.qa_pass === inspect.candidate.qa_total ? "text-emerald-400" : "text-rose-400"}>{inspect.candidate.qa_pass}/{inspect.candidate.qa_total}</b></span>
                  {inspect.delta_teds !== null && (
                    <span className="mono text-slate-300">vs Base: <DeltaBadge delta={inspect.delta_teds} /></span>
                  )}
                </div>
                <div className="flex items-center gap-1.5 flex-wrap">
                  {inspect.error_tags.length === 0 ? (
                    <span className="text-[11px] mono text-emerald-400">exact match</span>
                  ) : (
                    inspect.error_tags.map((tag) => (
                      <span key={tag} className="px-1.5 py-0.5 text-[10px] mono rounded bg-rose-950/60 text-rose-200 border border-rose-700/50">{tag}</span>
                    ))
                  )}
                </div>
              </div>

              {/* Left Image | Center Predicted Table | Right GT / Baseline / QA */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-3">
                {/* LEFT: Original Image */}
                <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg flex flex-col overflow-hidden">
                  <div className="px-3 py-2 border-b border-[#1f2937] flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-200">1. Original Image</span>
                    <div className="flex items-center gap-1">
                      <button onClick={() => setZoom("fit")} className={`px-1.5 py-0.5 rounded text-[10px] mono ${zoom === "fit" ? "bg-sky-500/20 text-sky-300" : "text-slate-400"}`}>Fit</button>
                      <button onClick={() => setZoom("100")} className={`px-1.5 py-0.5 rounded text-[10px] mono ${zoom === "100" ? "bg-sky-500/20 text-sky-300" : "text-slate-400"}`}><ZoomOut className="w-3 h-3 inline" /> 100%</button>
                      <button onClick={() => setZoom("150")} className={`px-1.5 py-0.5 rounded text-[10px] mono ${zoom === "150" ? "bg-sky-500/20 text-sky-300" : "text-slate-400"}`}><ZoomIn className="w-3 h-3 inline" /> 150%</button>
                    </div>
                  </div>
                  <div className="p-2 bg-[#090c10] overflow-auto max-h-[460px] flex-1">
                    <img
                      src={inspect.image_url}
                      alt={`${inspect.dataset} ${inspect.tid}`}
                      className={zoom === "fit" ? "w-full h-auto rounded border border-[#1f2937]" : zoom === "100" ? "max-w-none rounded border border-[#1f2937]" : "max-w-none w-[150%] rounded border border-[#1f2937]"}
                    />
                  </div>
                  <div className="px-3 py-1.5 border-t border-[#1f2937] text-[10px] text-slate-400 flex items-center gap-1.5">
                    <Info className="w-3 h-3 text-slate-500 shrink-0" />
                    {inspect.has_coords
                      ? "Real bounding boxes loaded from artifact coordinates."
                      : "No pixel bbox coordinates stored in prediction artifact — not fabricated."}
                  </div>
                </div>

                {/* CENTER: Predicted Table Structure */}
                <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg flex flex-col overflow-hidden">
                  <div className="px-3 py-2 border-b border-[#1f2937] flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-200">2. Candidate Structure ({inspect.candidate.rows}×{inspect.candidate.cols})</span>
                    <span className="text-[10px] text-slate-400">Click cell to inspect</span>
                  </div>
                  <div className="p-2 overflow-auto max-h-[490px] flex-1">
                    {inspect.candidate.cells.length > 0 ? (
                      renderGridTable(inspect.candidate.cells, true)
                    ) : (
                      <div className="text-xs text-rose-400 p-4">Empty / unparseable prediction.</div>
                    )}
                  </div>
                </div>

                {/* RIGHT: Ground Truth / Baseline / QA */}
                <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg flex flex-col overflow-hidden">
                  <div className="px-3 py-2 border-b border-[#1f2937] flex items-center justify-between text-xs">
                    <span className="font-semibold text-slate-200">3. Reference</span>
                    <div className="flex items-center gap-1 bg-[#090c10] p-0.5 rounded border border-[#1f2937] text-[10px]">
                      <button onClick={() => setRightTab("gt")} className={`px-2 py-0.5 rounded ${rightTab === "gt" ? "bg-[#1c2636] text-emerald-300" : "text-slate-400"}`}>GT ({inspect.gt.rows}×{inspect.gt.cols})</button>
                      {inspect.baseline && (
                        <button onClick={() => setRightTab("baseline")} className={`px-2 py-0.5 rounded ${rightTab === "baseline" ? "bg-[#1c2636] text-sky-300" : "text-slate-400"}`}>Baseline</button>
                      )}
                      <button onClick={() => setRightTab("qa")} className={`px-2 py-0.5 rounded ${rightTab === "qa" ? "bg-[#1c2636] text-amber-300" : "text-slate-400"}`}>QA ({inspect.candidate.qa_pass}/{inspect.candidate.qa_total})</button>
                    </div>
                  </div>
                  <div className="p-2 overflow-auto max-h-[490px] flex-1">
                    {rightTab === "gt" && renderGridTable(inspect.gt.cells, false)}
                    {rightTab === "baseline" && inspect.baseline && renderGridTable(inspect.baseline.cells, false)}
                    {rightTab === "qa" && (
                      <div className="space-y-2">
                        {inspect.qa_details.map((q) => (
                          <div key={q.index} className={`p-2 rounded border text-xs ${q.passed ? "bg-emerald-950/20 border-emerald-800/40" : "bg-rose-950/30 border-rose-800/50"}`}>
                            <div className="flex items-center justify-between gap-2">
                              <span className="text-[10px] mono uppercase text-slate-400">{q.type}</span>
                              <div className="flex items-center gap-1.5">
                                {q.regression && <span className="text-[10px] mono text-rose-300 bg-rose-950 px-1.5 rounded">QA REGRESSION</span>}
                                {q.passed ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" /> : <AlertCircle className="w-3.5 h-3.5 text-rose-400" />}
                              </div>
                            </div>
                            <div className="mt-1 text-slate-200">{q.question}</div>
                            <div className="mt-1 grid grid-cols-2 gap-2 mono text-[11px]">
                              <div><span className="text-slate-500">GT:</span> <span className="text-emerald-300">{String(q.expected)}</span></div>
                              <div><span className="text-slate-500">Pred:</span> <span className={q.passed ? "text-emerald-300" : "text-rose-300"}>{q.pred_answer || "∅"}</span></div>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </div>

              {/* Cell Detail + Linked Hypotheses & ADRs */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
                <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-3 text-xs space-y-2">
                  <div className="font-semibold text-slate-200">Selected Cell Inspector</div>
                  {selectedCell ? (
                    <div className="space-y-1.5">
                      <div className="mono text-slate-300">
                        Position: <b className="text-sky-300">(r={selectedCell.r}, c={selectedCell.c})</b> · Span: <b>rs={selectedCell.rs}, cs={selectedCell.cs}</b>
                        {selectedCell.gt_rs ? ` (GT: rs=${selectedCell.gt_rs}, cs=${selectedCell.gt_cs})` : ""}
                      </div>
                      <div className="grid grid-cols-2 gap-2 bg-[#090c10] p-2 rounded border border-[#1f2937] mono">
                        <div><span className="text-slate-500">Pred:</span> <span className="text-slate-100">{selectedCell.text || "∅"}</span></div>
                        <div><span className="text-slate-500">GT:</span> <span className="text-emerald-300">{selectedCell.gt_text ?? "(no matching origin)"}</span></div>
                      </div>
                      <div className="flex flex-wrap gap-1">
                        {selectedCell.flags.length === 0 ? (
                          <span className="text-emerald-400 mono">exact match</span>
                        ) : (
                          selectedCell.flags.map((f) => (
                            <span key={f} className="px-1.5 py-0.5 rounded bg-slate-800 text-amber-300 mono text-[10px]">{f}</span>
                          ))
                        )}
                      </div>
                    </div>
                  ) : (
                    <div className="text-slate-500">Select a cell in the candidate grid.</div>
                  )}
                </div>

                <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-3 text-xs space-y-2">
                  <div className="font-semibold text-slate-200">Linked Agent Hypotheses & ADRs</div>
                  {inspect.related_adrs.length === 0 && inspect.related_experiments.length === 0 ? (
                    <div className="text-slate-500">No linked ADR or experiment records for this table's tags yet.</div>
                  ) : (
                    <div className="space-y-1.5 max-h-28 overflow-y-auto">
                      {inspect.related_adrs.map((a) => (
                        <div key={a.id} className="bg-[#111722] border border-[#1f2937] rounded px-2 py-1 flex items-center justify-between">
                          <span className="mono text-violet-300">{a.id}: {a.title}</span>
                          <StatusBadge status={a.status} />
                        </div>
                      ))}
                      {inspect.related_experiments.map((e) => (
                        <div key={e.exp_id} className="bg-[#111722] border border-[#1f2937] rounded px-2 py-1 flex items-center justify-between gap-2">
                          <span className="truncate text-slate-300"><b className="mono text-sky-300">{e.exp_id}</b> ({e.agent_id}): {e.hypothesis}</span>
                          <DeltaBadge delta={e.delta_final} />
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
