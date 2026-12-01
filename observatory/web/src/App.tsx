import { useCallback, useEffect, useState } from "react";
import { Activity, BarChart3, Eye, GitBranch, Network, Radio, ShieldCheck, FlaskConical } from "lucide-react";
import { apiGet, useObservatoryStream } from "./api";
import type { AgentInfo, Experiment, Mode, OverviewResponse } from "./types";
import { CommandCenter } from "./views/CommandCenter";
import { ExperimentLandscape } from "./views/ExperimentLandscape";
import { BenchmarkObservatory } from "./views/BenchmarkObservatory";
import { ErrorExplorer } from "./views/ErrorExplorer";
import { ActivityFeed } from "./views/ActivityFeed";
import { KnowledgeGraph } from "./views/KnowledgeGraph";
import { GovernanceView } from "./views/GovernanceView";
import { ErrorBoundary } from "./components/ErrorBoundary";

type TabKey = "overview" | "landscape" | "benchmarks" | "errors" | "feed" | "graph" | "governance";

const TABS: Array<{ key: TabKey; path: string; label: string; icon: typeof Activity }> = [
  { key: "overview", path: "/", label: "Command Center", icon: Activity },
  { key: "landscape", path: "/landscape", label: "Experiment Landscape", icon: GitBranch },
  { key: "benchmarks", path: "/benchmarks", label: "Benchmark Observatory", icon: BarChart3 },
  { key: "errors", path: "/errors", label: "Visual Error Explorer", icon: Eye },
  { key: "feed", path: "/feed", label: "Activity Feed", icon: Radio },
  { key: "graph", path: "/graph", label: "Knowledge Graph", icon: Network },
  { key: "governance", path: "/governance", label: "Governance & ADRs", icon: ShieldCheck },
];

function pathToTab(pathname: string): TabKey {
  const hit = TABS.find((t) => t.path === pathname);
  return hit ? hit.key : "overview";
}

export function App() {
  const [mode, setMode] = useState<Mode>("live");
  const [tab, setTab] = useState<TabKey>(() => pathToTab(window.location.pathname));
  const [overview, setOverview] = useState<OverviewResponse | null>(null);
  const [expData, setExpData] = useState<{ experiments: Experiment[]; edges: Array<{ source: string; target: string; kind: string }>; agents: AgentInfo[] } | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  // Jump context for Visual Error Explorer
  const [errTarget, setErrTarget] = useState<{ dataset: string; tid: string; candidate?: string; baseline?: string }>({
    dataset: "dev",
    tid: "table_016",
  });

  const navigate = (nextTab: string) => {
    const t = (TABS.find((x) => x.key === nextTab)?.key || "overview") as TabKey;
    setTab(t);
    const p = TABS.find((x) => x.key === t)?.path || "/";
    if (window.location.pathname !== p) {
      window.history.pushState({}, "", p);
    }
  };

  useEffect(() => {
    const onPop = () => setTab(pathToTab(window.location.pathname));
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const reloadCore = useCallback(() => {
    apiGet<OverviewResponse>("/api/overview", mode).then(setOverview).catch(() => {});
    apiGet<{ experiments: Experiment[]; edges: Array<{ source: string; target: string; kind: string }>; agents: AgentInfo[] }>("/api/experiments", mode)
      .then(setExpData)
      .catch(() => {});
    setRefreshKey((k) => k + 1);
  }, [mode]);

  useEffect(() => {
    reloadCore();
  }, [reloadCore]);

  const { connected, lastTick, flashKey } = useObservatoryStream(mode, reloadCore);

  const openTableInspector = (tid: string, dataset = "dev", candidate?: string, baseline?: string) => {
    setErrTarget({ dataset, tid, candidate, baseline });
    navigate("errors");
  };

  return (
    <div className="min-h-screen bg-[#090c10] text-[#e5ecf4] flex flex-col">
      {/* Explicit Demo Warning Banner */}
      {mode === "demo" && (
        <div className="bg-amber-500/15 border-b border-amber-500/40 px-4 py-1.5 text-xs text-amber-200 flex items-center justify-center gap-2">
          <FlaskConical className="w-3.5 h-3.5 text-amber-400" />
          <span>
            <b>SYNTHETIC DEMO FIXTURE ACTIVE (3-Parallel-Agent Simulation)</b> — Real `data/dev` images & official `evaluate.py` diffs, simulated agent heartbeats/proposals. Switch back to <b>LIVE READ-ONLY</b> for actual repo telemetry.
          </span>
        </div>
      )}

      {/* Top Scientific Telemetry Bar */}
      <header key={flashKey} className={`bg-[#0c1118] border-b border-[#1f2937] px-4 lg:px-6 py-3 ${flashKey > 0 ? "sse-flash" : ""}`}>
        <div className="max-w-[1600px] mx-auto flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-2.5 h-2.5 rounded-sm bg-sky-400" />
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-sm font-semibold tracking-tight text-slate-100">TableSalt Research Observatory</h1>
                <span className="px-1.5 py-0.5 text-[10px] mono rounded bg-slate-800 text-slate-300 border border-[#2a3649]">READ-ONLY</span>
              </div>
              <div className="text-[11px] text-slate-400 mono truncate max-w-md">
                {overview?.repo_root || "Connecting…"}
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3 flex-wrap">
            {/* SSE Connection Pill */}
            <div className="flex items-center gap-1.5 px-2.5 py-1 rounded bg-[#090c10] border border-[#1f2937] text-[11px] mono">
              <span className={`w-2 h-2 rounded-full ${mode === "demo" ? "bg-amber-400" : connected ? "bg-emerald-400" : "bg-rose-400"}`} />
              <span className="text-slate-300">
                {mode === "demo" ? "DEMO FIXTURE" : connected ? "LIVE SSE" : "RECONNECTING"}
              </span>
              {lastTick && <span className="text-slate-500">· {lastTick}</span>}
            </div>

            {/* Live vs Demo Switcher */}
            <div className="flex items-center bg-[#090c10] p-0.5 rounded border border-[#1f2937] text-xs">
              <button
                onClick={() => setMode("live")}
                className={`px-2.5 py-1 rounded mono text-[11px] transition ${mode === "live" ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40" : "text-slate-400 hover:text-slate-200"}`}
              >
                LIVE READ-ONLY
              </button>
              <button
                onClick={() => setMode("demo")}
                className={`px-2.5 py-1 rounded mono text-[11px] transition ${mode === "demo" ? "bg-amber-500/20 text-amber-300 border border-amber-500/40" : "text-slate-400 hover:text-slate-200"}`}
              >
                DEMO FIXTURE (3-AGENT)
              </button>
            </div>
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav className="max-w-[1600px] mx-auto mt-3 flex items-center gap-1 overflow-x-auto pb-0.5">
          {TABS.map(({ key, label, icon: Icon }) => {
            const active = tab === key;
            return (
              <button
                key={key}
                onClick={() => navigate(key)}
                className={`px-3 py-1.5 rounded text-xs font-medium flex items-center gap-1.5 whitespace-nowrap transition ${
                  active
                    ? "bg-[#161f2e] text-sky-300 border border-sky-500/40"
                    : "text-slate-400 hover:text-slate-200 hover:bg-[#111722] border border-transparent"
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {label}
              </button>
            );
          })}
        </nav>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-[1600px] w-full mx-auto p-4 lg:p-6">
        <ErrorBoundary key={`${tab}:${mode}`} title={TABS.find((t) => t.key === tab)?.label}>
          {tab === "overview" && (
            <CommandCenter
              data={overview}
              onInspectTable={(tid, ds) => openTableInspector(tid, ds || "dev")}
              onNavigate={navigate}
            />
          )}
          {tab === "landscape" && (
            <ExperimentLandscape
              experiments={expData?.experiments || []}
              edges={expData?.edges || []}
              agents={expData?.agents || []}
              onOpenErrorExplorer={(cand, ds) => openTableInspector("table_016", ds, cand)}
            />
          )}
          {tab === "benchmarks" && (
            <BenchmarkObservatory
              mode={mode}
              onInspectRegression={(tid, ds, cand, base) => openTableInspector(tid, ds, cand, base)}
            />
          )}
          {tab === "errors" && (
            <ErrorExplorer
              mode={mode}
              initialDataset={errTarget.dataset}
              initialTid={errTarget.tid}
              initialCandidate={errTarget.candidate}
              initialBaseline={errTarget.baseline}
            />
          )}
          {tab === "feed" && (
            <ActivityFeed
              mode={mode}
              refreshKey={refreshKey}
              onInspectTable={(tid) => openTableInspector(tid, "dev")}
            />
          )}
          {tab === "graph" && <KnowledgeGraph mode={mode} />}
          {tab === "governance" && <GovernanceView mode={mode} />}
        </ErrorBoundary>
      </main>
    </div>
  );
}
export default App;
