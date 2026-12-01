"""End-to-end tests for TableSalt Research Observatory (Read-Only, Live Repo, Phase F 3-Agent Concurrency)."""
from __future__ import annotations

import asyncio
import json
import shutil
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from server.app import create_app
from server.config import ObservatoryConfig
from server.stream import event_stream

LIVE_REPO = Path("/Users/samuelfleig/Projects/01_WORK/tablesalt")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


@pytest.fixture(scope="module")
def live_client() -> TestClient:
    app = create_app(LIVE_REPO)
    return TestClient(app)


# ---------------------------------------------------------------------------
# 1. Read-Only & Security Invariants
# ---------------------------------------------------------------------------

def test_security_and_readonly_invariants(live_client: TestClient) -> None:
    gov = live_client.get("/api/governance").json()
    assert gov["read_only"] is True
    assert gov["write_endpoints_enabled"] is False

    # Reject path traversal on image endpoint
    for bad_path in (
        "/api/images/..%2f../README.md",
        "/api/images/dev/..%2f..%2fREADME.md",
        "/api/images/dev/nonexistent_table",
    ):
        r = live_client.get(bad_path)
        assert r.status_code in (400, 404)

    # Disallow POST/PUT/DELETE mutations on API
    assert live_client.post("/api/governance").status_code == 405
    assert live_client.post("/api/overview").status_code == 405


# ---------------------------------------------------------------------------
# 2. Real Live Repo Integration Tests
# ---------------------------------------------------------------------------

def test_live_overview_and_honest_agents(live_client: TestClient) -> None:
    r = live_client.get("/api/overview")
    assert r.status_code == 200
    d = r.json()
    assert d["mode"] == "live"
    assert d["is_demo"] is False
    assert d["baseline"]["metrics"]["final"] == 0.9659
    assert "MinerU" in d["baseline"]["label"]
    # Honest: no active agents in live repo unless actually running
    assert isinstance(d["runtime"]["active_agents_count"], int)
    # Latest improvement reflects MEASUREMENTS.md postprocess P0..P5 while still locally_measured
    assert d["latest_improvement"]["metrics"]["final"] == 0.9862
    assert d["latest_improvement"]["governance_stage"] == "locally_measured"


def test_live_benchmarks_compare_bootstrap_and_signtest(live_client: TestClient) -> None:
    r = live_client.get("/api/benchmarks/compare?dataset=dev&baseline=paddleocr-vl&candidate=mineru2.5-1.2b")
    assert r.status_code == 200
    d = r.json()
    assert d["n_tables"] == 24
    assert len(d["ci95"]) == 2 and d["ci95"][0] < d["ci95"][1]
    assert d["sign_test_p"] is not None
    assert d["wins"] + d["losses"] + d["ties"] == 24
    assert any(nf["tid"] == "table_016" for nf in d["negative_flips"])


def test_live_error_inspector_and_no_fabricated_coords(live_client: TestClient) -> None:
    for tid in ("table_000", "table_008", "table_016", "table_023"):
        r = live_client.get(
            f"/api/errors/inspect?dataset=dev&tid={tid}&candidate=mineru2.5-1.2b&baseline=paddleocr-vl"
        )
        assert r.status_code == 200
        d = r.json()
        assert d["has_coords"] is False
        assert d["coords"] is None
        assert d["gt"]["rows"] >= 7
        assert len(d["candidate"]["cells"]) > 0

    # Verify table_016 captures collapsed header & 0/5 QA
    d16 = live_client.get(
        "/api/errors/inspect?dataset=dev&tid=table_016&candidate=mineru2.5-1.2b&baseline=paddleocr-vl"
    ).json()
    assert d16["candidate"]["qa_pass"] == 0
    assert d16["candidate"]["qa_total"] == 5
    assert "collapsed-header-row" in d16["error_tags"]

    # Verify table_000 rowspan=2 header parses accurately with occupied-cell tracking (4 cols, not 5)
    d0 = live_client.get(
        "/api/errors/inspect?dataset=dev&tid=table_000&candidate=mineru2.5-1.2b"
    ).json()
    assert d0["gt"]["cols"] == 4
    assert d0["candidate"]["cols"] == 4


def test_live_knowledge_graph_and_demo_isolation(live_client: TestClient) -> None:
    kg = live_client.get("/api/knowledge").json()
    assert "collapsed-header-row" in kg["dossiers"]
    assert any(n["id"] == "adr:ADR-001" for n in kg["nodes"])

    demo = live_client.get("/api/overview?mode=demo").json()
    assert demo["is_demo"] is True
    assert demo["mode"] == "demo"
    assert len(demo["runtime"]["agents"]) == 3


# ---------------------------------------------------------------------------
# 3. Phase F — Live 3-Parallel-Agent Concurrency + SSE + Restart Persistence
# ---------------------------------------------------------------------------

def test_phase_f_three_parallel_agents_and_restart_persistence(tmp_path: Path) -> None:
    # Build isolated temporary repo copy referencing real data/dev & official scorers
    repo = tmp_path / "repo"
    repo.mkdir()
    for fname in ("evaluate.py", "eval_qa.py", "score_all.py"):
        shutil.copy2(LIVE_REPO / fname, repo / fname)
    shutil.copytree(LIVE_REPO / "data" / "dev", repo / "data" / "dev")
    shutil.copytree(LIVE_REPO / "challenge" / "autoresearch" / "shared", repo / "challenge" / "autoresearch" / "shared")
    (repo / "challenge" / "ERRORS.md").write_text((LIVE_REPO / "challenge" / "ERRORS.md").read_text())
    (repo / "challenge" / "DECISIONS.md").write_text((LIVE_REPO / "challenge" / "DECISIONS.md").read_text())
    (repo / "challenge" / "MEASUREMENTS.md").write_text((LIVE_REPO / "challenge" / "MEASUREMENTS.md").read_text())
    (repo / "metrics").mkdir()

    shared = repo / "challenge" / "autoresearch" / "shared"
    (shared / "agents").mkdir(parents=True, exist_ok=True)
    preds_root = repo / "predictions"
    (preds_root / "base-model").mkdir(parents=True)
    for p in (LIVE_REPO / "predictions" / "paddleocr-vl").glob("table_*.html"):
        shutil.copy2(p, preds_root / "base-model" / p.name)

    lock = threading.Lock()
    manifest = json.loads((repo / "data" / "dev" / "manifest.json").read_text())

    def append_jsonl(path: Path, obj: dict) -> None:
        with lock:
            with path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(obj) + "\n")

    def run_agent(agent_id: str, axis: str, exp_id: str, mode_kind: str) -> None:
        # Phase 1: Running heartbeat
        hb = {
            "agent_id": agent_id,
            "axis": axis,
            "state": "scoring",
            "current_exp_id": exp_id,
            "hypothesis": f"{agent_id} testing {axis}",
            "started_at": _now_iso(),
            "heartbeat_ts": _now_iso(),
            "container": f"ts-variant-{agent_id.split('-')[1]}",
            "scorer_calls_used": 1,
            "last_event": f"{agent_id} scoring {exp_id}",
        }
        (shared / "agents" / f"{agent_id}.json").write_text(json.dumps(hb))

        # Write real predictions for this agent's experiment
        pdir = preds_root / exp_id
        pdir.mkdir(parents=True, exist_ok=True)
        for e in manifest:
            tid = e["id"]
            shutil.copy2(preds_root / "base-model" / f"{tid}.html", pdir / f"{tid}.html")
        if mode_kind == "win_with_regression":
            # Fix table_008 & table_016, regress table_000
            for tid in ("table_008", "table_016"):
                shutil.copy2(repo / "data" / "dev" / tid / "gt" / "table.html", pdir / f"{tid}.html")
            shutil.copy2(LIVE_REPO / "predictions" / "lighton-ocr-3-0.8b" / "table_000.html", pdir / "table_000.html")
        elif mode_kind == "clean_win":
            shutil.copy2(repo / "data" / "dev" / "table_015" / "gt" / "table.html", pdir / "table_015.html")

        time.sleep(0.05)

        exp_rec = {
            "exp_id": exp_id,
            "parent_exp_id": "base-model",
            "baseline_exp_id": "base-model",
            "agent_id": agent_id,
            "component": f"patch/{agent_id}.py",
            "hypothesis": f"{agent_id} testing {axis}",
            "error_classes": ["collapsed-header-row"] if mode_kind == "win_with_regression" else ["number-format"],
            "dataset": "dev",
            "provenance": "local_dev",
            "status": "completed" if mode_kind != "fail" else "failed",
            "governance_stage": "locally_measured",
            "pred_dir": f"predictions/{exp_id}",
            "patch_diff": f"--- a/patch/{agent_id}.py\n+++ b/patch/{agent_id}.py\n+# {exp_id}",
            "adr_id": "ADR-002" if mode_kind == "clean_win" else None,
            "metrics": {"final": 0.970 if mode_kind == "clean_win" else 0.955},
            "delta_final": 0.013 if mode_kind == "clean_win" else -0.002,
            "scorer_calls_delta": 1,
            "scorer_calls_total": 1,
            "created_at": _now_iso(),
            "finished_at": _now_iso(),
        }
        append_jsonl(shared / "experiments.jsonl", exp_rec)
        append_jsonl(shared / "events.jsonl", {
            "event_id": f"evt-{exp_id}",
            "ts": _now_iso(),
            "type": "regression_detected" if mode_kind == "win_with_regression" else "benchmark_finished",
            "agent_id": agent_id,
            "exp_id": exp_id,
            "source": "shared/experiments.jsonl",
            "summary": f"{exp_id} finished ({mode_kind})",
            "rationale": "Concurrent 3-agent E2E test",
            "error_classes": exp_rec["error_classes"],
            "tids": ["table_000"] if mode_kind == "win_with_regression" else ["table_015"],
        })

    # Write baseline + ADR-002 + proposal before agents finish
    append_jsonl(shared / "experiments.jsonl", {
        "exp_id": "base-model", "is_baseline": True, "label": "Base VLM", "agent_id": "judge",
        "dataset": "dev", "provenance": "local_dev", "status": "verified", "governance_stage": "integrated",
        "pred_dir": "predictions/base-model", "metrics": {"final": 0.9570}, "delta_final": 0.0,
    })
    (shared / "adr" / "ADR-002.md").write_text(
        "## ADR-002 — Accept clean number fix (2026-11-20, status: accepted)\n"
        "Context: exp-b fixes table_015.\nOptions: A raw / B patch.\nChoice: B (exp-b).\nEvidence: 0 regressions.\nRevisit: never.\n"
    )
    (shared / "proposals" / "prop-b.json").write_text(json.dumps({
        "proposal_id": "prop-b", "exp_id": "exp-b", "baseline_exp_id": "base-model",
        "agent_id": "agent-b", "state": "accepted", "governance_stage": "integrated",
        "dataset": "dev", "provenance": "promotion_gate", "delta_final": 0.013,
        "ci95": [0.002, 0.024], "sign_test_p": 0.01, "n_improved": 1, "n_regressed": 0,
        "regressed_tids": [], "adr_id": "ADR-002", "rationale": "Verified gain",
        "decided_at": _now_iso(),
    }))

    threads = [
        threading.Thread(target=run_agent, args=("agent-a", "collapsed-header-row", "exp-a", "win_with_regression")),
        threading.Thread(target=run_agent, args=("agent-b", "number-format", "exp-b", "clean_win")),
        threading.Thread(target=run_agent, args=("agent-c", "t3-preproc", "exp-c", "fail")),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    app1 = create_app(repo)
    c1 = TestClient(app1)

    # All 3 agents tracked independently with fresh live running heartbeats
    ov = c1.get("/api/overview").json()
    assert ov["runtime"]["active_agents_count"] == 3
    assert {"agent-a", "agent-b", "agent-c"} <= {a["agent_id"] for a in ov["runtime"]["agents"]}

    # Concrete table regression visible in compare & Visual Error Explorer
    cmp_res = c1.get("/api/benchmarks/compare?dataset=dev&baseline=base-model&candidate=exp-a").json()
    assert any(nf["tid"] == "table_000" for nf in cmp_res["negative_flips"])

    err_ins = c1.get("/api/errors/inspect?dataset=dev&tid=table_000&candidate=exp-a&baseline=base-model").json()
    assert err_ins["delta_teds"] < 0
    assert any("regression" in cell["flags"] for cell in err_ins["candidate"]["cells"])

    # Trace experiment -> patch -> ADR -> Knowledge Graph error class
    exp_b_det = c1.get("/api/experiments/exp-b").json()
    assert exp_b_det["adr"]["id"] == "ADR-002"
    assert exp_b_det["proposal"]["state"] == "accepted"
    assert "patch/agent-b.py" in exp_b_det["experiment"]["patch_diff"]

    kg = c1.get("/api/knowledge").json()
    assert "number-format" in kg["dossiers"]
    assert any(h["exp_id"] == "exp-b" for h in kg["dossiers"]["number-format"]["tested_hypotheses"])

    # SSE stream yields initial connected event and live state_changed when an artifact changes
    async def check_sse() -> list[str]:
        cfg = ObservatoryConfig.from_env(repo)
        gen = event_stream(cfg, mode="live")
        first = await asyncio.wait_for(gen.__anext__(), timeout=3.0)
        # Trigger real file mutation while stream waits
        (shared / "events.jsonl").write_text(
            (shared / "events.jsonl").read_text() + json.dumps({
                "event_id": "evt-live-ping", "ts": _now_iso(), "type": "patch_created",
                "agent_id": "agent-a", "exp_id": "exp-a", "source": "shared/events.jsonl",
                "summary": "Live SSE event", "rationale": "SSE check", "error_classes": [], "tids": [],
            }) + "\n"
        )
        second = await asyncio.wait_for(gen.__anext__(), timeout=4.0)
        await gen.aclose()
        return [first, second]

    sse_msgs = asyncio.run(check_sse())
    assert "event: connected" in sse_msgs[0]
    assert "event: event_appended" in sse_msgs[1] or "event: state_changed" in sse_msgs[1]

    # Simulate restart: mark agents completed, build brand-new FastAPI app instance, verify history survives
    for aid in ("agent-a", "agent-b", "agent-c"):
        p = shared / "agents" / f"{aid}.json"
        hb = json.loads(p.read_text())
        hb["state"] = "completed"
        p.write_text(json.dumps(hb))

    app2 = create_app(repo)
    c2 = TestClient(app2)
    exps2 = c2.get("/api/experiments").json()["experiments"]
    exp_ids2 = {e["exp_id"] for e in exps2}
    assert {"base-model", "exp-a", "exp-b", "exp-c"} <= exp_ids2
    assert c2.get("/api/overview").json()["runtime"]["active_agents_count"] == 0
