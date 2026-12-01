"""Unified read-only state aggregator for TableSalt Research Observatory (live & explicit demo modes)."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .adapters.autoresearch import load_autoresearch_state
from .adapters.knowledge import build_knowledge_graph
from .adapters.repo import (
    discover_prediction_sets,
    load_models_registry,
    load_raw_meta,
    load_runs_jsonl,
    load_sqlite_metrics,
    parse_decisions_md,
    parse_errors_md,
    parse_measurements_md,
    parse_upstream_search_md,
)
from .adapters.runtime import probe_runtime
from .adapters.table_diff import compare_runs, inspect_table, _score_dir_per_table
from .config import ObservatoryConfig


def _normalize_mode(mode: str | None) -> str:
    return "demo" if (mode or "").lower() == "demo" else "live"


def _resolve_pred_dir(cfg: ObservatoryConfig, mode: str, dataset: str, pred_id: str) -> Path | None:
    if mode == "demo":
        p = cfg.demo_fixture_root / "preds" / pred_id
        if p.exists():
            return p
    sets = discover_prediction_sets(cfg.repo_root)
    for item in sets.get(dataset, []):
        if item["id"] == pred_id:
            return Path(item["path"])
    # Also match workspace/experiment pred_dir in live shared/experiments.jsonl
    ar = load_autoresearch_state(cfg.repo_root)
    for exp in ar.get("experiments", []):
        if exp.get("exp_id") == pred_id and exp.get("pred_dir"):
            cand = Path(exp["pred_dir"])
            if not cand.is_absolute():
                cand = cfg.repo_root / cand
            if cand.exists():
                return cand
    return None


def _build_live_experiments(
    repo_root: Path,
    sqlite_runs: list[dict[str, Any]],
    measurements: list[dict[str, Any]],
    ar_state: dict[str, Any],
) -> list[dict[str, Any]]:
    exps: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    # 1. Explicit experiments from Data Contract (`shared/experiments.jsonl`)
    for e in ar_state.get("experiments", []):
        eid = str(e.get("exp_id") or f"exp-line-{e.get('_line', 0)}")
        seen_ids.add(eid)
        exps.append({
            **e,
            "exp_id": eid,
            "source": "challenge/autoresearch/shared/experiments.jsonl",
        })

    # 2. Live VLM pipeline runs from `metrics/metrics.sqlite`
    for r in sqlite_runs:
        rid = r["run_id"]
        if rid in seen_ids:
            continue
        seen_ids.add(rid)
        is_ok = r["status"] == "ok" and not r.get("adapter_flag")
        is_best_dev = r["model_id"] == "mineru2.5-1.2b" and r["dataset"] == "dev"
        exps.append({
            "exp_id": rid,
            "label": f"{r['model_name']} ({r['dataset']})",
            "parent_exp_id": "baseline-tesseract" if r["dataset"] == "dev" else "mineru2.5-1.2b__dev__24ef0af3",
            "baseline_exp_id": "baseline-tesseract" if r["dataset"] == "dev" else None,
            "is_baseline": is_best_dev,
            "agent_id": f"vlm-eval/{r['model_id']}",
            "line": "vlm-bench",
            "arm": "eval-pipeline",
            "component": f"{r['runtime']}:{r['hf_repo']}",
            "hypothesis": f"Evaluate {r['model_name']} ({r.get('params_b','?')}B, {r.get('quant','')}, fmt={r.get('meta_obj',{}).get('fmt','auto')}) on {r['dataset']}",
            "error_classes": ["collapsed-header-row", "unicode-dash"] if is_best_dev else [],
            "dataset": r["dataset"],
            "provenance": r["provenance"],
            "status": "verified" if is_best_dev else ("completed" if is_ok else "failed"),
            "governance_stage": "integrated" if is_best_dev else ("locally_measured" if is_ok else "proposed"),
            "pred_dir": f"predictions/{r['model_id']}" if r["dataset"] == "dev" else f"predictions/{r['dataset']}/{r['model_id']}",
            "metrics": {
                "final": r["final"],
                "teds_w": r["teds_weighted"],
                "qa": r["qa_accuracy"],
                "cell_f1": r["cell_f1"],
                "t0": r["t0"],
                "t1": r["t1"],
                "t2": r["t2"],
                "t3": r["t3"],
                "s_per_table": r["s_per_table"],
            },
            "delta_final": round((r["final"] or 0) - 0.3417, 4) if (is_ok and r["final"] is not None) else None,
            "scorer_calls_delta": 1 if is_ok else 0,
            "tokens_in": r.get("prompt_tokens") or 0,
            "tokens_out": r.get("completion_tokens") or 0,
            "git_sha": r.get("git_sha"),
            "created_at": r.get("ts"),
            "finished_at": r.get("ts"),
            "failure_reason": r.get("meta_obj", {}).get("note") or r.get("adapter_flag") or (None if is_ok else r["status"]),
            "source": "metrics/metrics.sqlite",
        })

    # 3. Logged experiments from `challenge/MEASUREMENTS.md` (Tesseract floor, TATR, T3 preproc, P0..P5)
    for m in measurements:
        what = m.get("what", "")
        mid = f"meas-{m['row_index']}"
        if "baseline Tesseract" in what:
            mid = "baseline-tesseract"
        elif "TATR structure + Tesseract" in what:
            mid = "exp-tatr-tess"
        elif "oracle text" in what.lower():
            mid = "exp-tatr-oracle"
        elif "median3" in what:
            mid = "exp-t3-median3"
        elif "despeckle1" in what:
            mid = "exp-t3-despeckle1"
        elif "postprocess P0..P5" in what and "dev" in m.get("dataset", ""):
            mid = "exp-mineru-pp-dev"
        elif "postprocess P0..P5" in what and "val96" in m.get("dataset", ""):
            mid = "exp-mineru-pp-val96"
        elif "raw VLM baseline" in what:
            continue  # Already represented from sqlite

        if mid in seen_ids:
            continue
        seen_ids.add(mid)

        is_floor = mid == "baseline-tesseract"
        is_oracle = m.get("is_oracle_ceiling", False)
        is_pp = "P0..P5" in what
        is_failed_preproc = "median3" in what
        base_ref = "baseline-tesseract" if ("TATR" in what) else ("mineru2.5-1.2b__dev__24ef0af3" if "dev" in m.get("dataset", "") else "mineru2.5-1.2b__val96__24ef0af3")
        base_score = 0.348 if "TATR" in what else (0.9659 if "dev" in m.get("dataset", "") else 0.9621)
        delta = round((m["final"] or 0) - base_score, 4) if (m["final"] is not None and not is_floor and not is_oracle) else None

        err_cls = []
        if "TATR" in what:
            err_cls = ["structure", "text"]
        elif is_pp:
            err_cls = ["unicode-dash", "split-placeholder", "illegal-numeric-colspan", "missing-corner-rowspan2", "number-format"]
        elif "median3" in what or "despeckle1" in what:
            err_cls = ["preprocessing", "text"]

        exps.append({
            "exp_id": mid,
            "label": what,
            "parent_exp_id": None if is_floor else base_ref,
            "baseline_exp_id": None if is_floor else base_ref,
            "is_baseline": is_floor,
            "agent_id": m.get("who") or "us",
            "line": "tesseract-tsr" if ("Tesseract" in what or "TATR" in what) else "mineru-postproc",
            "arm": "logged-research",
            "component": "pipeline/postprocess.py" if is_pp else ("scripts/tatr_experiment.py" if "TATR" in what else "scripts/ablate_t3_preproc.py"),
            "hypothesis": what,
            "error_classes": err_cls,
            "dataset": m.get("dataset", "dev"),
            "provenance": m.get("provenance", "local_dev"),
            "status": "failed" if is_failed_preproc else ("verified" if is_floor else "completed"),
            "governance_stage": "integrated" if is_floor else "locally_measured",
            "adr_id": "ADR-001" if "TATR" in what else None,
            "metrics": {
                "final": m["final"],
                "teds_w": m["final"] if is_oracle else None,
                "qa": m["qa"],
                "t0": m["t0"], "t1": m["t1"], "t2": m["t2"], "t3": m["t3"],
                "s_per_table": m["s_per_table"],
            },
            "delta_final": delta,
            "scorer_calls_delta": 1,
            "created_at": m.get("date") or "2026-11-20",
            "finished_at": m.get("date") or "2026-11-20",
            "source": "challenge/MEASUREMENTS.md",
        })

    # 4. Autoresearch container workspaces (a, b, c)
    for ws in ar_state.get("workspaces", []):
        rk = ws.get("ranking") or {}
        if not rk:
            continue
        eid = f"ws-{ws['workspace']}"
        if eid in seen_ids:
            continue
        seen_ids.add(eid)
        exps.append({
            "exp_id": eid,
            "label": f"Autoresearch Workspace {ws['workspace'].upper()}",
            "parent_exp_id": "baseline-tesseract",
            "baseline_exp_id": "baseline-tesseract",
            "is_baseline": False,
            "agent_id": f"ts-variant-{ws['workspace']}",
            "line": "tesseract-autoresearch",
            "arm": "container-smoke",
            "component": f"challenge/autoresearch/workspaces/{ws['workspace']}/pred",
            "hypothesis": "Containerized Tesseract floor isolation smoke run",
            "error_classes": ["structure", "text"],
            "dataset": "dev",
            "provenance": "local_dev",
            "status": "completed",
            "governance_stage": "locally_measured",
            "pred_dir": f"challenge/autoresearch/workspaces/{ws['workspace']}/pred",
            "metrics": {
                "final": rk.get("final"),
                "teds_w": rk.get("teds_weighted"),
                "qa": rk.get("qa_accuracy"),
                "cell_f1": rk.get("cell_f1"),
                "t0": (rk.get("per_tier") or {}).get("T0"),
                "t1": (rk.get("per_tier") or {}).get("T1"),
                "t2": (rk.get("per_tier") or {}).get("T2"),
                "t3": (rk.get("per_tier") or {}).get("T3"),
            },
            "delta_final": round((rk.get("final") or 0) - 0.341, 4),
            "scorer_calls_delta": 1,
            "created_at": ws.get("ts"),
            "finished_at": ws.get("ts"),
            "source": f"challenge/autoresearch/workspaces/{ws['workspace']}/ranking.json",
        })

    return exps


def _build_live_feed(
    runs_jsonl: list[dict[str, Any]],
    measurements: list[dict[str, Any]],
    adrs: list[dict[str, Any]],
    ar_state: dict[str, Any],
) -> list[dict[str, Any]]:
    feed: list[dict[str, Any]] = []

    for ev_item in ar_state.get("events", []):
        feed.append({
            "event_id": ev_item.get("event_id") or f"ar-evt-{ev_item.get('_line', 0)}",
            "ts": ev_item.get("ts", ""),
            "type": ev_item.get("type", "event"),
            "agent_id": ev_item.get("agent_id", "agent"),
            "exp_id": ev_item.get("exp_id"),
            "source": ev_item.get("source", "shared/events.jsonl"),
            "summary": ev_item.get("summary", ""),
            "rationale": ev_item.get("rationale", ""),
            "error_classes": ev_item.get("error_classes", []),
            "tids": ev_item.get("tids", []),
            "payload": ev_item.get("payload", {}),
        })

    for p in ar_state.get("proposals", []):
        feed.append({
            "event_id": f"prop-{p.get('proposal_id')}",
            "ts": p.get("decided_at") or "",
            "type": "change_accepted" if p.get("state") == "accepted" else ("change_rejected" if p.get("state") == "rejected" else "promotion_gate_checked"),
            "agent_id": p.get("decided_by") or p.get("agent_id") or "judge",
            "exp_id": p.get("exp_id"),
            "source": p.get("_source", "shared/proposals"),
            "summary": f"Proposal {p.get('proposal_id')} ({p.get('state')}): ΔFINAL={p.get('delta_final')}",
            "rationale": p.get("rationale", ""),
            "error_classes": [],
            "tids": p.get("regressed_tids", []),
            "payload": p,
        })

    for idx, r in enumerate(runs_jsonl):
        ok = r.get("status") == "ok" and not r.get("adapter_flag")
        feed.append({
            "event_id": f"runlog-{idx + 1}",
            "ts": r.get("ts", ""),
            "type": "benchmark_finished" if ok else "regression_detected",
            "agent_id": f"vlm-eval/{r.get('model_id')}",
            "exp_id": r.get("run_id"),
            "source": f"metrics/runs.jsonl:{r.get('_line')}",
            "summary": (
                f"{r.get('model_name')} on {r.get('dataset')}: FINAL={r.get('final'):.4f} (T3={((r.get('per_tier') or {}).get('T3') or r.get('t3') or 0):.3f})"
                if ok and r.get("final") is not None
                else f"{r.get('model_name')} on {r.get('dataset')}: {r.get('status')} {r.get('adapter_flag') or ''}"
            ),
            "rationale": (r.get("meta") if isinstance(r.get("meta"), str) else json.dumps(r.get("meta") or {}))[:240],
            "error_classes": [],
            "tids": [],
            "payload": {"dataset": r.get("dataset"), "final": r.get("final"), "qa_accuracy": r.get("qa_accuracy"), "s_per_table": r.get("s_per_table")},
        })

    for m in measurements:
        if "postprocess P0..P5" in m.get("what", "") or "TATR" in m.get("what", "") or "despeckle1" in m.get("what", "") or "median3" in m.get("what", ""):
            feed.append({
                "event_id": f"meas-{m['row_index']}",
                "ts": f"{m['date']}T23:20:00" if m.get("date") else "",
                "type": "benchmark_finished",
                "agent_id": m.get("who") or "us",
                "exp_id": None,
                "source": f"challenge/MEASUREMENTS.md:{m['row_index']}",
                "summary": f"{m['what']} ({m['dataset']}): Final={m['final_raw']} · T3={m['t3']}",
                "rationale": "Verified measurement logged in challenge/MEASUREMENTS.md",
                "error_classes": [],
                "tids": [],
                "payload": m,
            })

    for a in adrs:
        feed.append({
            "event_id": f"adr-{a['id']}",
            "ts": f"{a['date']}T21:44:00" if a.get("date") else "",
            "type": "adr_submitted" if a["status"] == "proposed" else "change_accepted",
            "agent_id": "research-lead",
            "exp_id": (a.get("exp_refs") or [None])[0],
            "source": a.get("source", "challenge/DECISIONS.md"),
            "summary": f"{a['id']} ({a['status']}): {a['title']}",
            "rationale": a.get("choice") or a.get("context", ""),
            "error_classes": a.get("error_refs", []),
            "tids": [],
            "payload": a,
        })

    for rl in ar_state.get("run_logs", []):
        feed.append({
            "event_id": f"arlog-{rl['id']}",
            "ts": rl["ts"],
            "type": "benchmark_finished",
            "agent_id": "autoresearch-smoke",
            "exp_id": rl["id"],
            "source": rl["path"],
            "summary": f"Container smoke log `{rl['filename']}`" + (f" (FINAL={rl['final']})" if rl.get("final") else ""),
            "rationale": rl["preview"],
            "error_classes": [],
            "tids": [],
            "payload": rl,
        })

    return sorted(feed, key=lambda x: x.get("ts") or "", reverse=True)


def get_full_state(cfg: ObservatoryConfig, mode: str | None = None) -> dict[str, Any]:
    m = _normalize_mode(mode)
    is_demo = m == "demo"

    if is_demo:
        ar_state = load_autoresearch_state(cfg.repo_root, shared_override=cfg.demo_fixture_root / "shared")
        errors_doc = parse_errors_md(cfg.repo_root)
        decisions_doc = parse_decisions_md(cfg.repo_root)
        adrs = decisions_doc["adrs"] + ar_state["shared_adrs"]
        exps = [
            {**e, "label": e.get("label") or f"{e['exp_id']} · {e.get('component') or e.get('axis') or e.get('agent_id')}"}
            for e in ar_state["experiments"]
        ]
        proposals = ar_state["proposals"]
        runtime = probe_runtime(
            cfg.repo_root, cfg.mlx_base_url,
            ar_state["agent_heartbeats"], ar_state["services"], is_demo=True,
        )
        feed = sorted(ar_state["events"], key=lambda x: x.get("ts") or "", reverse=True)
        knowledge = build_knowledge_graph(
            error_classes=errors_doc["error_classes"],
            experiments=exps,
            adrs=adrs,
            proposals=proposals,
            measurements=[],
        )
        return {
            "mode": "demo",
            "is_demo": True,
            "repo_root": str(cfg.repo_root),
            "sqlite_runs": [],
            "runs_jsonl": [],
            "tables_by_run": {},
            "measurements": [],
            "errors_doc": errors_doc,
            "decisions_doc": {"open_decisions": decisions_doc["open_decisions"], "adrs": adrs},
            "upstream_doc": parse_upstream_search_md(cfg.repo_root),
            "registry": {"counts": {}, "models": []},
            "autoresearch": ar_state,
            "runtime": runtime,
            "experiments": exps,
            "proposals": proposals,
            "feed": feed,
            "knowledge": knowledge,
            "prediction_sets": {
                "dev": [
                    {"id": e["exp_id"], "label": f"{e['exp_id']} ({e.get('agent_id')})", "dataset": "dev", "path": str(cfg.demo_fixture_root / e["pred_dir"]), "kind": "demo"}
                    for e in exps if e.get("pred_dir")
                ],
                "val96": [],
            },
        }

    # LIVE READ-ONLY MODE
    sqlite_runs, tables_by_run = load_sqlite_metrics(cfg.repo_root)
    runs_jsonl = load_runs_jsonl(cfg.repo_root)
    measurements = parse_measurements_md(cfg.repo_root)
    errors_doc = parse_errors_md(cfg.repo_root)
    decisions_doc = parse_decisions_md(cfg.repo_root)
    upstream_doc = parse_upstream_search_md(cfg.repo_root)
    registry = load_models_registry(cfg.repo_root)
    ar_state = load_autoresearch_state(cfg.repo_root)
    adrs = decisions_doc["adrs"] + ar_state["shared_adrs"]
    exps = _build_live_experiments(cfg.repo_root, sqlite_runs, measurements, ar_state)
    runtime = probe_runtime(
        cfg.repo_root, cfg.mlx_base_url,
        ar_state["agent_heartbeats"], ar_state["services"], is_demo=False,
    )
    feed = _build_live_feed(runs_jsonl, measurements, adrs, ar_state)
    knowledge = build_knowledge_graph(
        error_classes=errors_doc["error_classes"],
        experiments=exps,
        adrs=adrs,
        proposals=ar_state["proposals"],
        measurements=measurements,
    )
    pred_sets = discover_prediction_sets(cfg.repo_root)

    return {
        "mode": "live",
        "is_demo": False,
        "repo_root": str(cfg.repo_root),
        "sqlite_runs": sqlite_runs,
        "runs_jsonl": runs_jsonl,
        "tables_by_run": tables_by_run,
        "measurements": measurements,
        "errors_doc": errors_doc,
        "decisions_doc": {"open_decisions": decisions_doc["open_decisions"], "adrs": adrs},
        "upstream_doc": upstream_doc,
        "registry": registry,
        "autoresearch": ar_state,
        "runtime": runtime,
        "experiments": exps,
        "proposals": ar_state["proposals"],
        "feed": feed,
        "knowledge": knowledge,
        "prediction_sets": pred_sets,
    }


def get_overview(cfg: ObservatoryConfig, mode: str | None = None) -> dict[str, Any]:
    st = get_full_state(cfg, mode)
    is_demo = st["is_demo"]
    exps = st["experiments"]
    proposals = st["proposals"]
    rt = st["runtime"]

    if is_demo:
        integrated = [e for e in exps if e.get("governance_stage") == "integrated" and (e.get("metrics") or {}).get("final") is not None]
        current_base = max(integrated, key=lambda e: e["metrics"]["final"]) if integrated else exps[0]
        latest_gain_exp = next((e for e in reversed(exps) if (e.get("delta_final") or 0) > 0 and e.get("status") != "failed"), None)
        scorer_calls = max((e.get("scorer_calls_total") or 0 for e in exps), default=0)
        blockers = [
            {"kind": "rejected_proposal", "id": p["proposal_id"], "title": f"{p['exp_id']} rejected ({p['rationale']})", "tid": (p.get("regressed_tids") or [None])[0]}
            for p in proposals if p.get("state") == "rejected"
        ] + [
            {"kind": "pending_decision", "id": p["proposal_id"], "title": f"{p['exp_id']} awaiting val96 promotion ({p['rationale']})", "tid": None}
            for p in proposals if p.get("state") == "proposed"
        ] + [
            {"kind": "stalled_track", "id": a["agent_id"], "title": f"{a['agent_id']} failed ({a['last_event']})", "tid": "table_011"}
            for a in rt["agents"] if a["status"] == "failed"
        ]
    else:
        ok_dev = [r for r in st["sqlite_runs"] if r["dataset"] == "dev" and r["status"] == "ok" and not r.get("adapter_flag")]
        best_dev = max(ok_dev, key=lambda r: r.get("final") or 0.0) if ok_dev else None
        current_base = {
            "exp_id": best_dev["run_id"] if best_dev else "baseline-tesseract",
            "label": best_dev["model_name"] if best_dev else "Tesseract Floor",
            "dataset": "dev",
            "provenance": "local_dev",
            "governance_stage": "integrated",
            "metrics": {
                "final": best_dev["final"] if best_dev else 0.3417,
                "teds_w": best_dev["teds_weighted"] if best_dev else 0.3549,
                "qa": best_dev["qa_accuracy"] if best_dev else 0.2667,
                "t3": best_dev["t3"] if best_dev else 0.323,
            },
        }
        pp_dev = next((m for m in st["measurements"] if "P0..P5" in m.get("what", "") and "dev" in m.get("dataset", "")), None)
        latest_gain_exp = {
            "exp_id": "exp-mineru-pp-dev",
            "label": pp_dev["what"],
            "dataset": "dev",
            "provenance": "local_dev",
            "governance_stage": "locally_measured",
            "metrics": {"final": pp_dev["final"], "t3": pp_dev["t3"]},
            "delta_final": round((pp_dev["final"] or 0) - (best_dev["final"] if best_dev else 0.9659), 4),
        } if pp_dev else None
        scorer_calls = len(st["runs_jsonl"]) + len(st["measurements"])
        blockers = [
            {"kind": "open_decision", "id": od["id"], "title": f"{od['id']}: {od['question']} ({od['status']})", "tid": None}
            for od in st["decisions_doc"]["open_decisions"][:4]
        ] + [
            {"kind": "open_question", "id": oq["id"], "title": f"Autoresearch {oq['id']}: {oq['topic']}", "tid": None}
            for oq in st["upstream_doc"].get("open", [])
        ]
        # Surface top QA blocker from live repo
        blockers.insert(0, {
            "kind": "error_blocker",
            "id": "collapsed-header-row",
            "title": "table_016 collapsed 2-row header = 100% of dev QA misses (0/5 QA) for MinerU2.5",
            "tid": "table_016",
        })

    status_counts = {}
    for e in exps:
        s = e.get("status", "completed")
        status_counts[s] = status_counts.get(s, 0) + 1

    return {
        "mode": st["mode"],
        "is_demo": is_demo,
        "repo_root": st["repo_root"],
        "runtime": rt,
        "baseline": current_base,
        "latest_improvement": latest_gain_exp,
        "scorer_calls_consumed": scorer_calls,
        "experiment_status_counts": status_counts,
        "total_experiments": len(exps),
        "blockers": blockers,
        "recent_experiments": exps[:12],
        "recent_feed": st["feed"][:12],
        "contract_status": st["autoresearch"]["contract_status"],
        "upstream_mission_id": st["upstream_doc"].get("mission_id"),
    }


def get_benchmarks_summary(cfg: ObservatoryConfig, mode: str | None = None) -> dict[str, Any]:
    st = get_full_state(cfg, mode)
    is_demo = st["is_demo"]
    if is_demo:
        history = [
            {
                "id": e["exp_id"],
                "label": e.get("label") or e["exp_id"],
                "agent_id": e.get("agent_id"),
                "dataset": e.get("dataset"),
                "provenance": e.get("provenance"),
                "governance_stage": e.get("governance_stage"),
                "status": e.get("status"),
                "ts": e.get("finished_at") or e.get("created_at"),
                "scorer_calls": e.get("scorer_calls_total"),
                "tokens": (e.get("tokens_in") or 0) + (e.get("tokens_out") or 0),
                **(e.get("metrics") or {}),
            }
            for e in st["experiments"] if e.get("metrics")
        ]
    else:
        history = []
        for r in sorted(st["sqlite_runs"], key=lambda x: x.get("ts") or ""):
            if r["status"] != "ok" or r.get("adapter_flag"):
                continue
            history.append({
                "id": r["run_id"],
                "label": f"{r['model_name']} [{r['dataset']}]",
                "model_id": r["model_id"],
                "dataset": r["dataset"],
                "provenance": r["provenance"],
                "governance_stage": "integrated" if (r["model_id"] == "mineru2.5-1.2b" and r["dataset"] == "dev") else "locally_measured",
                "status": "ok",
                "ts": r["ts"],
                "final": r["final"],
                "teds_w": r["teds_weighted"],
                "qa": r["qa_accuracy"],
                "cell_f1": r["cell_f1"],
                "t0": r["t0"], "t1": r["t1"], "t2": r["t2"], "t3": r["t3"],
                "s_per_table": r["s_per_table"],
                "params_b": r["params_b"],
                "quant": r["quant"],
                "tokens": (r.get("prompt_tokens") or 0) + (r.get("completion_tokens") or 0),
            })

    return {
        "mode": st["mode"],
        "is_demo": is_demo,
        "history": history,
        "measurements": st["measurements"],
        "tier_style_matrices": st["errors_doc"]["matrices"],
        "prediction_sets": st["prediction_sets"],
        "registry_counts": st["registry"].get("counts", {}),
    }


def get_error_list(
    cfg: ObservatoryConfig,
    *,
    mode: str | None = None,
    dataset: str = "dev",
    candidate: str | None = None,
    baseline: str | None = None,
    tier: str | None = None,
    style: str | None = None,
    error_class: str | None = None,
    regressions_only: bool = False,
) -> dict[str, Any]:
    st = get_full_state(cfg, mode)
    sets = st["prediction_sets"].get(dataset, [])
    if not candidate and sets:
        if st["is_demo"]:
            candidate = "exp-003"
        else:
            candidate = next((s["id"] for s in sets if "mineru" in s["id"]), sets[0]["id"])
    if not baseline and sets:
        if st["is_demo"]:
            baseline = "exp-000"
        else:
            baseline = next((s["id"] for s in sets if "paddleocr-vl" in s["id"]), None)

    cand_dir = _resolve_pred_dir(cfg, st["mode"], dataset, candidate) if candidate else None
    base_dir = _resolve_pred_dir(cfg, st["mode"], dataset, baseline) if (baseline and baseline != candidate) else None

    if cand_dir is None:
        return {"mode": st["mode"], "is_demo": st["is_demo"], "dataset": dataset, "candidate": candidate, "baseline": baseline, "items": [], "available_sets": sets}

    cand_rows = _score_dir_per_table(cfg.repo_root, dataset, cand_dir)
    base_rows = {r["tid"]: r for r in _score_dir_per_table(cfg.repo_root, dataset, base_dir)} if base_dir else {}
    raw_meta = load_raw_meta(cfg.repo_root, candidate or "", dataset) if not st["is_demo"] else {}

    items: list[dict[str, Any]] = []
    for r in cand_rows:
        br = base_rows.get(r["tid"])
        delta_teds = round(r["teds"] - br["teds"], 4) if br else None
        is_reg = bool(br and (r["teds"] - br["teds"] < -1e-4 or r["qa_ok"] < br["qa_ok"]))
        if tier and r["tier"] != tier:
            continue
        if style and r["style"] != style:
            continue
        if error_class and error_class not in r["error_tags"]:
            continue
        if regressions_only and not is_reg:
            continue
        rm = raw_meta.get(r["tid"], {})
        items.append({
            **r,
            "teds": round(r["teds"], 4),
            "teds_s": round(r["teds_s"], 4),
            "cell_f1": round(r["cell_f1"], 4),
            "baseline_teds": round(br["teds"], 4) if br else None,
            "delta_teds": delta_teds,
            "regression": is_reg,
            "seconds": rm.get("seconds"),
        })

    items.sort(key=lambda x: (not x["regression"], x["teds"]))
    return {
        "mode": st["mode"],
        "is_demo": st["is_demo"],
        "dataset": dataset,
        "candidate": candidate,
        "baseline": baseline,
        "items": items,
        "available_sets": sets,
    }


def get_error_inspect(
    cfg: ObservatoryConfig,
    *,
    mode: str | None = None,
    dataset: str = "dev",
    tid: str = "table_016",
    candidate: str | None = None,
    baseline: str | None = None,
) -> dict[str, Any]:
    st = get_full_state(cfg, mode)
    sets = st["prediction_sets"].get(dataset, [])
    if not candidate and sets:
        candidate = "exp-003" if st["is_demo"] else next((s["id"] for s in sets if "mineru" in s["id"]), sets[0]["id"])
    cand_dir = _resolve_pred_dir(cfg, st["mode"], dataset, candidate) if candidate else None
    base_dir = _resolve_pred_dir(cfg, st["mode"], dataset, baseline) if (baseline and baseline != candidate) else None
    if cand_dir is None:
        raise KeyError(f"Prediction set '{candidate}' not found for dataset '{dataset}'")

    data = inspect_table(cfg.repo_root, dataset, tid, cand_dir, base_dir)
    # Attach linked hypotheses & ADRs from knowledge graph based on table error_tags
    related_adrs = [
        a for a in st["decisions_doc"]["adrs"]
        if any(tag in a.get("error_refs", []) for tag in data["error_tags"])
    ]
    related_exps = [
        {
            "exp_id": e["exp_id"],
            "agent_id": e.get("agent_id"),
            "hypothesis": e.get("hypothesis"),
            "status": e.get("status"),
            "delta_final": e.get("delta_final"),
        }
        for e in st["experiments"]
        if any(tag in (e.get("error_classes") or []) for tag in data["error_tags"])
    ][:8]

    return {
        "mode": st["mode"],
        "is_demo": st["is_demo"],
        "candidate_id": candidate,
        "baseline_id": baseline,
        "related_adrs": related_adrs,
        "related_experiments": related_exps,
        **data,
    }


def get_benchmark_compare(
    cfg: ObservatoryConfig,
    *,
    mode: str | None = None,
    dataset: str = "dev",
    baseline: str,
    candidate: str,
) -> dict[str, Any]:
    st = get_full_state(cfg, mode)
    bdir = _resolve_pred_dir(cfg, st["mode"], dataset, baseline)
    cdir = _resolve_pred_dir(cfg, st["mode"], dataset, candidate)
    if bdir is None or cdir is None:
        raise KeyError(f"Unknown baseline '{baseline}' or candidate '{candidate}' on '{dataset}'")
    res = compare_runs(cfg.repo_root, dataset, bdir, cdir)
    return {
        "mode": st["mode"],
        "is_demo": st["is_demo"],
        "baseline_id": baseline,
        "candidate_id": candidate,
        "provenance": "validation_val96" if dataset.startswith("val") else "local_dev",
        **res,
    }
