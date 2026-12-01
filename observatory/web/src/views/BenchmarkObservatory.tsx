import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiGet } from "../api";
import type { CompareResponse, Mode } from "../types";
import { DeltaBadge, fmtScore, GovernanceBadge, ProvenanceBadge } from "../components/Badges";

interface SummaryData {
  mode: Mode;
  is_demo: boolean;
  history: Array<Record<string, any>>;
  measurements: Array<Record<string, any>>;
  tier_style_matrices: Array<{ title: string; rows: Array<{ tier: string; grid: string; hlines: string; borderless: string }> }>;
  prediction_sets: Record<string, Array<{ id: string; label: string; kind: string }>>;
}

interface Props {
  mode: Mode;
  onInspectRegression: (tid: string, dataset: string, candidateId: string, baselineId: string) => void;
}

function pickDefaultPair(sets: Array<{ id: string }>, isDemo: boolean): [string, string] {
  if (sets.length < 2) {
    return [sets[0]?.id || "", ""];
  }
  const prefBase = isDemo ? "exp-000" : "paddleocr-vl";
  const prefCand = isDemo ? "exp-002" : "mineru2.5-1.2b";
  const base = sets.find((s) => s.id === prefBase)?.id || sets[0].id;
  let cand = sets.find((s) => s.id === prefCand && s.id !== base)?.id || "";
  if (!cand) {
    cand = sets.find((s) => s.id !== base)?.id || sets[1].id;
  }
  return [base, cand];
}

export function BenchmarkObservatory({ mode, onInspectRegression }: Props) {
  const [summary, setSummary] = useState<SummaryData | null>(null);
  const [dataset, setDataset] = useState<string>("dev");
  const [baseline, setBaseline] = useState<string>("");
  const [candidate, setCandidate] = useState<string>("");
  const [compare, setCompare] = useState<CompareResponse | null>(null);
  const [loadingCmp, setLoadingCmp] = useState(false);
  const [cmpError, setCmpError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    apiGet<SummaryData>("/api/benchmarks/summary", mode)
      .then((d) => {
        if (cancelled) return;
        const nonEmpty = Object.entries(d.prediction_sets)
          .filter(([, list]) => list.length > 0)
          .map(([k]) => k);
        const bestDs = (d.prediction_sets.dev?.length ? "dev" : nonEmpty[0]) || "dev";
        const sets = d.prediction_sets[bestDs] || [];
        const [defBase, defCand] = pickDefaultPair(sets, d.is_demo);
        setSummary(d);
        setDataset(bestDs);
        setBaseline(defBase);
        setCandidate(defCand);
        setCompare(null);
        setCmpError(null);
      })
      .catch((err) => {
        if (cancelled) return;
        setCmpError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      cancelled = true;
    };
  }, [mode]);

  const handleDatasetChange = (nextDs: string) => {
    const sets = summary?.prediction_sets[nextDs] || [];
    const [nextBase, nextCand] = pickDefaultPair(sets, Boolean(summary?.is_demo));
    setDataset(nextDs);
    setBaseline(nextBase);
    setCandidate(nextCand);
    setCompare(null);
    setCmpError(null);
  };

  useEffect(() => {
    const sets = summary?.prediction_sets[dataset] || [];
    const valid =
      Boolean(summary) &&
      sets.length >= 2 &&
      Boolean(baseline) &&
      Boolean(candidate) &&
      baseline !== candidate &&
      sets.some((s) => s.id === baseline) &&
      sets.some((s) => s.id === candidate);
    if (!valid) {
      setCompare(null);
      setLoadingCmp(false);
      setCmpError(null);
      return;
    }

    let cancelled = false;
    setLoadingCmp(true);
    setCmpError(null);
    apiGet<CompareResponse>(
      `/api/benchmarks/compare?dataset=${encodeURIComponent(dataset)}&baseline=${encodeURIComponent(baseline)}&candidate=${encodeURIComponent(candidate)}`,
      mode
    )
      .then((res) => {
        if (!cancelled) setCompare(res);
      })
      .catch((err) => {
        if (!cancelled) {
          setCompare(null);
          setCmpError(err instanceof Error ? err.message : String(err));
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingCmp(false);
      });

    return () => {
      cancelled = true;
    };
  }, [summary, dataset, baseline, candidate, mode]);

  if (!summary) {
    return <div className="p-8 text-slate-400 mono text-sm">Loading benchmark observatory…</div>;
  }

  const setsForDs = summary.prediction_sets[dataset] || [];
  const canCompare = setsForDs.length >= 2 && Boolean(baseline) && Boolean(candidate) && baseline !== candidate;

  const chartHistory = summary.history.map((h) => {
    const rawName = String(h.model_id || h.id);
    const disambig = h.dataset && h.dataset !== "dev" ? `${rawName} [${h.dataset}]` : rawName;
    const shortName = disambig.length > 18 ? `${disambig.slice(0, 17)}…` : disambig;
    const fullLabel = h.label || disambig;
    return {
      shortName,
      fullLabel,
      final: h.final,
      teds_w: h.teds_w,
      qa: h.qa,
      cell_f1: h.cell_f1,
      t0: h.t0,
      t1: h.t1,
      t2: h.t2,
      t3: h.t3,
      s_per_table: h.s_per_table,
      provenance: h.provenance,
    };
  });

  const topTierRuns = [...chartHistory]
    .filter((h) => typeof h.final === "number")
    .sort((a, b) => b.final - a.final)
    .slice(0, 8);

  const perTableChartData = (compare?.per_table || []).map((row) => ({
    tid: row.tid,
    tier: row.tier,
    tableStyle: row.style,
    delta_combined: row.delta_combined,
    delta_teds: row.delta_teds,
    baseline_teds: row.baseline_teds,
    candidate_teds: row.candidate_teds,
    baseline_qa: (row as { baseline_qa?: string }).baseline_qa,
    candidate_qa: (row as { candidate_qa?: string }).candidate_qa,
  }));

  return (
    <div className="space-y-6">
      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-slate-100">FINAL, TEDS_w, QA & Cell F1 Across Runs</h3>
            <span className="text-[11px] text-slate-400 mono">Official: 0.85·TEDSw + 0.15·QA</span>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartHistory} margin={{ top: 8, right: 16, left: 28, bottom: 28 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                <XAxis
                  dataKey="shortName"
                  tick={{ fill: "#8b9bb4", fontSize: 10 }}
                  interval={chartHistory.length > 14 ? 1 : 0}
                  angle={-28}
                  textAnchor="end"
                  height={68}
                />
                <YAxis
                  domain={[0, 1]}
                  ticks={[0, 0.2, 0.4, 0.6, 0.8, 1.0]}
                  tickFormatter={(v: number) => v.toFixed(1)}
                  tick={{ fill: "#8b9bb4", fontSize: 11 }}
                  width={36}
                />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f141c", borderColor: "#334155", fontSize: 12 }}
                  labelFormatter={(_label, payload) => payload?.[0]?.payload?.fullLabel || ""}
                />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line type="monotone" dataKey="final" stroke="#38bdf8" strokeWidth={2} dot={{ r: 3 }} name="FINAL" />
                <Line type="monotone" dataKey="teds_w" stroke="#10b981" strokeWidth={1.5} dot={false} name="TEDS_w" />
                <Line type="monotone" dataKey="qa" stroke="#f59e0b" strokeWidth={1.5} dot={false} name="QA" />
                <Line type="monotone" dataKey="cell_f1" stroke="#818cf8" strokeWidth={1.5} dot={false} name="CellF1" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-slate-100">Degradation Tiers T0–T3 (Top 8 Runs by FINAL)</h3>
            <span className="text-[11px] text-slate-400 mono">Weights: T0=0.1 · T1=0.2 · T2=0.3 · T3=0.4</span>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={topTierRuns} margin={{ top: 8, right: 16, left: 16, bottom: 28 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                <XAxis
                  dataKey="shortName"
                  tick={{ fill: "#8b9bb4", fontSize: 10 }}
                  interval={0}
                  angle={-25}
                  textAnchor="end"
                  height={68}
                />
                <YAxis
                  domain={[0, 1]}
                  ticks={[0, 0.25, 0.5, 0.75, 1.0]}
                  tickFormatter={(v: number) => v.toFixed(2)}
                  tick={{ fill: "#8b9bb4", fontSize: 11 }}
                  width={40}
                />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0f141c", borderColor: "#334155", fontSize: 12 }}
                  labelFormatter={(_label, payload) => payload?.[0]?.payload?.fullLabel || ""}
                />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="t0" fill="#64748b" name="T0 Clean" />
                <Bar dataKey="t1" fill="#38bdf8" name="T1 Scan" />
                <Bar dataKey="t2" fill="#f59e0b" name="T2 Photo" />
                <Bar dataKey="t3" fill="#10b981" name="T3 Fax" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Interactive Baseline vs Candidate Paired Statistical Comparator */}
      <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1f2937] pb-3">
          <div>
            <h3 className="text-sm font-semibold text-slate-100">Baseline vs. Candidate Paired Comparator (Official Scorer + Bootstrap 95% CI)</h3>
            <p className="text-xs text-slate-400">Stratified paired bootstrap over tables (n=2000) + exact one-sided sign test + per-table negative flips.</p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <select value={dataset} onChange={(e) => handleDatasetChange(e.target.value)} className="bg-[#090c10] border border-[#2a3649] rounded px-2.5 py-1.5 text-slate-200 mono">
              {Object.entries(summary.prediction_sets).filter(([, list]) => list.length > 0).map(([ds]) => (
                <option key={ds} value={ds}>{ds}</option>
              ))}
            </select>
            <span className="text-slate-500">Baseline:</span>
            <select value={baseline} onChange={(e) => setBaseline(e.target.value)} className="bg-[#090c10] border border-[#2a3649] rounded px-2.5 py-1.5 text-slate-200 mono" disabled={setsForDs.length === 0}>
              {setsForDs.map((s) => <option key={s.id} value={s.id}>{s.label}</option>)}
            </select>
            <span className="text-slate-500">Candidate:</span>
            <select value={candidate} onChange={(e) => setCandidate(e.target.value)} className="bg-[#090c10] border border-[#2a3649] rounded px-2.5 py-1.5 text-slate-200 mono" disabled={setsForDs.length < 2}>
              {setsForDs.length < 2 ? (
                <option value="">—</option>
              ) : (
                setsForDs.map((s) => <option key={s.id} value={s.id}>{s.label}</option>)
              )}
            </select>
          </div>
        </div>

        {!canCompare && (
          <div className="bg-[#111722] border border-[#2a3649] rounded px-3.5 py-2.5 text-xs text-slate-300">
            At least 2 distinct prediction sets on <span className="mono text-sky-300">{dataset}</span> are needed for paired comparison ({setsForDs.length} available).
          </div>
        )}

        {cmpError && (
          <div className="bg-rose-500/10 border border-rose-500/40 rounded px-3.5 py-2.5 text-xs text-rose-200 mono">
            Failed to load paired comparison: {cmpError}
          </div>
        )}

        {loadingCmp && <div className="text-xs text-slate-400 mono">Running paired official scorer + bootstrap…</div>}

        {compare && canCompare && (
          <>
            <div className="grid grid-cols-2 md:grid-cols-6 gap-3 text-xs">
              <div className="bg-[#111722] border border-[#1f2937] rounded p-3">
                <div className="text-slate-400">Δ FINAL</div>
                <div className="text-lg mt-1"><DeltaBadge delta={compare.delta_final} /></div>
                <div className="mt-1"><ProvenanceBadge provenance={compare.provenance} /></div>
              </div>
              <div className="bg-[#111722] border border-[#1f2937] rounded p-3">
                <div className="text-slate-400">Paired 95% CI</div>
                <div className="text-sm mono text-slate-100 mt-1">[{compare.ci95[0].toFixed(4)}, {compare.ci95[1].toFixed(4)}]</div>
                <div className="text-[11px] text-slate-400 mt-1">{compare.ci95[0] > 0 ? "CI > 0 (significant)" : "Crosses 0"}</div>
              </div>
              <div className="bg-[#111722] border border-[#1f2937] rounded p-3">
                <div className="text-slate-400">Sign Test (1-sided)</div>
                <div className="text-sm mono text-slate-100 mt-1">p = {compare.sign_test_p ?? "—"}</div>
                <div className="text-[11px] text-slate-400 mt-1 mono">{compare.wins}W / {compare.losses}L / {compare.ties}T</div>
              </div>
              <div className="bg-[#111722] border border-[#1f2937] rounded p-3">
                <div className="text-slate-400">Δ TEDS_w / Δ QA</div>
                <div className="text-sm mt-1"><DeltaBadge delta={compare.delta_teds_w} /> · <DeltaBadge delta={compare.delta_qa} digits={3} /></div>
                <div className="text-[11px] text-slate-400 mt-1 mono">CellF1 <DeltaBadge delta={compare.delta_cell_f1} digits={3} /></div>
              </div>
              <div className="col-span-2 bg-[#111722] border border-[#1f2937] rounded p-3">
                <div className="text-slate-400 mb-1">Per-Tier Δ (T0–T3)</div>
                <div className="grid grid-cols-4 gap-2 mono text-xs">
                  {(["T0", "T1", "T2", "T3"] as const).map((t) => (
                    <div key={t} className="bg-[#090c10] rounded p-1.5 text-center border border-[#1f2937]">
                      <div className="text-[10px] text-slate-500">{t}</div>
                      <DeltaBadge delta={compare.tier_deltas[t]} digits={3} />
                    </div>
                  ))}
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="h-64 flex flex-col">
                <div className="text-xs text-slate-400 mb-2 shrink-0">Per-Table Score Delta (Candidate − Baseline)</div>
                <div className="flex-1 min-h-0">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={perTableChartData} margin={{ top: 8, right: 12, left: 4, bottom: 16 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                      <ReferenceLine y={0} stroke="#475569" />
                      <XAxis
                        dataKey="tid"
                        tick={{ fill: "#8b9bb4", fontSize: 9 }}
                        interval={Math.max(0, Math.floor(perTableChartData.length / 12))}
                      />
                      <YAxis tick={{ fill: "#8b9bb4", fontSize: 10 }} width={42} />
                      <Tooltip
                        contentStyle={{ backgroundColor: "#0f141c", borderColor: "#334155", fontSize: 11 }}
                        labelFormatter={(_label, payload) => {
                          const p = payload?.[0]?.payload;
                          return p ? `${p.tid} (${p.tier} · ${p.tableStyle})` : "";
                        }}
                        formatter={(value: any, _name: any, item: any) => {
                          const p = item?.payload;
                          const num = typeof value === "number" ? value : Number(value);
                          const deltaText = Number.isFinite(num) ? `${num >= 0 ? "+" : ""}${num.toFixed(4)}` : String(value);
                          const tedsText = p && typeof p.delta_teds === "number"
                            ? ` · ΔTEDS ${p.delta_teds >= 0 ? "+" : ""}${p.delta_teds.toFixed(4)}`
                            : "";
                          return [`${deltaText}${tedsText}`, "Δ Combined"];
                        }}
                      />
                      <Bar dataKey="delta_combined" name="Δ Combined" isAnimationActive={false}>
                        {perTableChartData.map((entry) => (
                          <Cell key={entry.tid} fill={entry.delta_combined >= 0 ? "#10b981" : "#f43f5e"} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="border border-[#1f2937] rounded bg-[#111722] p-3">
                <div className="text-xs font-semibold text-slate-200 mb-2">
                  Negative Flips / Regressions ({compare.negative_flips.length})
                </div>
                {compare.negative_flips.length === 0 ? (
                  <div className="text-xs text-emerald-400 py-6 text-center">Zero table-level regressions vs baseline.</div>
                ) : (
                  <div className="space-y-1.5 max-h-48 overflow-y-auto">
                    {compare.negative_flips.map((nf) => (
                      <div key={nf.tid} className="flex items-center justify-between text-xs bg-[#090c10] px-2.5 py-1.5 rounded border border-rose-900/50">
                        <div className="flex items-center gap-2">
                          <span className="mono text-rose-300 font-medium">{nf.tid}</span>
                          <span className="text-slate-400 mono">{nf.tier} · {nf.style}</span>
                          <span className="mono text-rose-400">{nf.delta_teds.toFixed(4)}</span>
                        </div>
                        <button
                          onClick={() => onInspectRegression(nf.tid, dataset, candidate, baseline)}
                          className="text-[11px] px-2 py-0.5 rounded bg-sky-500/15 text-sky-300 border border-sky-500/40 mono"
                        >
                          Inspect Diff
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </>
        )}
      </div>

      {/* Tier x Style Matrices & Logged Measurements */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {summary.tier_style_matrices.map((mat) => (
          <div key={mat.title} className="bg-[#0f141c] border border-[#1f2937] rounded-lg p-4">
            <h3 className="text-sm font-semibold text-slate-100 mb-2">{mat.title}</h3>
            <table className="w-full text-xs mono">
              <thead className="text-slate-400 border-b border-[#1f2937]">
                <tr>
                  <th className="py-1.5 text-left">Tier</th>
                  <th className="py-1.5 text-right">grid</th>
                  <th className="py-1.5 text-right">hlines</th>
                  <th className="py-1.5 text-right">borderless</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1f2937]">
                {mat.rows.map((r) => (
                  <tr key={r.tier}>
                    <td className="py-1.5 text-slate-200 font-semibold">{r.tier}</td>
                    <td className="py-1.5 text-right text-slate-300">{r.grid}</td>
                    <td className="py-1.5 text-right text-slate-300">{r.hlines}</td>
                    <td className="py-1.5 text-right text-slate-300">{r.borderless}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
      </div>

      {/* Run Resource & Latency Table */}
      <div className="bg-[#0f141c] border border-[#1f2937] rounded-lg overflow-hidden">
        <div className="px-4 py-3 border-b border-[#1f2937] flex items-center justify-between">
          <h3 className="text-sm font-semibold text-slate-100">Scored Runs Ledger (Latency, Tokens & Provenance)</h3>
          <span className="text-xs text-slate-400 mono">{summary.history.length} scored runs</span>
        </div>
        <div className="overflow-x-auto max-h-72">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#111722] text-slate-400 uppercase tracking-wider text-[10px] sticky top-0">
              <tr>
                <th className="px-3 py-2">Model / Run</th>
                <th className="px-3 py-2">Provenance</th>
                <th className="px-3 py-2">Governance</th>
                <th className="px-3 py-2 text-right">FINAL</th>
                <th className="px-3 py-2 text-right">TEDS_w</th>
                <th className="px-3 py-2 text-right">QA</th>
                <th className="px-3 py-2 text-right">T3</th>
                <th className="px-3 py-2 text-right">s/table</th>
                <th className="px-3 py-2 text-right">Tokens</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1f2937]">
              {summary.history.slice().reverse().map((h) => (
                <tr key={h.id} className="hover:bg-[#141b26]">
                  <td className="px-3 py-2 text-slate-200 font-medium">{h.label}</td>
                  <td className="px-3 py-2"><ProvenanceBadge provenance={h.provenance} /></td>
                  <td className="px-3 py-2"><GovernanceBadge stage={h.governance_stage} /></td>
                  <td className="px-3 py-2 text-right mono font-semibold text-slate-100">{fmtScore(h.final)}</td>
                  <td className="px-3 py-2 text-right mono text-slate-300">{fmtScore(h.teds_w)}</td>
                  <td className="px-3 py-2 text-right mono text-slate-300">{fmtScore(h.qa, 3)}</td>
                  <td className="px-3 py-2 text-right mono text-slate-300">{fmtScore(h.t3, 3)}</td>
                  <td className="px-3 py-2 text-right mono text-slate-400">{h.s_per_table ?? "—"}</td>
                  <td className="px-3 py-2 text-right mono text-slate-400">{h.tokens ? h.tokens.toLocaleString() : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
