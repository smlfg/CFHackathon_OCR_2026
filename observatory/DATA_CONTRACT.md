# TableSalt Research Observatory — Data Contract Proposal (Claude Autoresearch <-> Observatory)

The Observatory reads **existing** repo files today (read-only) and automatically upgrades live telemetry, lineage, proposals, and geometry overlays whenever Claude's autoresearch system emits the optional files below. **No changes to Claude's orchestrator or official scorers are required up front.**

---

## 1. Already Available Today (Zero Changes Needed)

| Source Path | Format | What Observatory Reads |
|---|---|---|
| `metrics/metrics.sqlite` (URI `mode=ro`) | SQLite (`runs`, `tables`) | Scored runs, per-tier TEDS `t0..t3`, `qa_accuracy`, `cell_f1`, `s_per_table`, tokens, `git_sha`, per-table `teds`, `cell_f1`, `qa` |
| `metrics/runs.jsonl` | JSONL | Full append-only run history across re-runs |
| `registry/models.json` | JSON | Model inventory (params, quant, runtime, OCRBench scores, status) |
| `raw/[<ds>/]<model>/meta.json` | JSON | Per-table latency (`seconds`) & token counts |
| `predictions/[<ds>/]<model>/<tid>.{html,json}` | HTML / JSON | Cell predictions rendered & diffed via `evaluate.py` + `eval_qa.py` |
| `data/<ds>/manifest.json`, `<tid>/gt/*`, `image.*` | JSON / HTML / Image | Ground truth tables, QA checks, original images |
| `challenge/MEASUREMENTS.md` | Markdown table | Non-VLM & post-processed experiments (TATR+Tess, TATR oracle, T3 preproc, MinerU+`P0..P5`) |
| `challenge/ERRORS.md` | Markdown | Named error classes (`unicode-dash`, `split-placeholder`, etc.), Tier×Style matrices, top-3 blockers |
| `challenge/DECISIONS.md` | Markdown | Open decisions table + `ADR-NNN` records (`status`, `context`, `options`, `choice`, `evidence`, `revisit`) |
| `challenge/autoresearch/UPSTREAM_SEARCH.md` | Markdown | Decided (`D1..D4`) & open (`O1..O5`) autoresearch protocol rules |
| `challenge/autoresearch/compose.yaml` & `runs/*.txt` | YAML / Text | Configured variant containers & container smoke logs |
| `challenge/autoresearch/workspaces/<v>/ranking.json` & `pred/` | JSON / HTML | Per-workspace latest ranking & HTML predictions |
| Host signals (`docker ps`, `ps`, `http://127.0.0.1:8099/health`) | OS / HTTP | True active processes, container exec vs idle `sleep infinity`, MLX loaded model |

---

## 2. Proposed Optional Non-Invasive Contract (For Live Multi-Agent Runs)

Write atomically (write temp file + `os.replace`) or append JSONL inside `challenge/autoresearch/shared/` (or `.coral/public/` if CORAL is adopted):

### A. Live Agent Heartbeat (`shared/agents/<agent_id>.json`)
```json
{
  "agent_id": "agent-a",
  "axis": "header-collapse",
  "state": "scoring",
  "current_exp_id": "exp-014",
  "hypothesis": "Preserve 2-row header split when row0 contains grouped colspan>1",
  "started_at": "2026-11-21T00:05:10Z",
  "heartbeat_ts": "2026-11-21T00:06:02Z",
  "pid": 41203,
  "container": "ts-variant-a",
  "scorer_calls_used": 6,
  "last_event": "Running score_all.py on val96"
}
```
*Rule:* `state` in `idle | hypothesizing | patching | inferring | scoring | proposing | completed | failed | waiting`. Observatory marks an agent `Running` **only** if `heartbeat_ts` is `< 60s` old and `state` is active (or a matching OS/container process is live).

### B. Immutable Experiment Log (`shared/experiments.jsonl`)
```json
{
  "exp_id": "exp-014",
  "parent_exp_id": "baseline-tess-001",
  "baseline_exp_id": "baseline-tess-001",
  "agent_id": "agent-a",
  "line": "tesseract",
  "arm": "n-agent",
  "trial_id": 1,
  "component": "baselines/cluster_headers.py",
  "hypothesis": "Preserve 2-row header split when row0 has colspan>1",
  "error_classes": ["collapsed-header-row", "header-row"],
  "dataset": "val96",
  "provenance": "validation_val96",
  "status": "completed",
  "governance_stage": "locally_measured",
  "pred_dir": "challenge/autoresearch/workspaces/a/pred",
  "patch_diff": "--- a/...\n+++ b/...",
  "metrics": {"final": 0.412, "teds_w": 0.430, "qa": 0.310, "cell_f1": 0.215, "t0": 0.61, "t1": 0.52, "t2": 0.31, "t3": 0.39, "s_per_table": 0.21},
  "delta_final": 0.071,
  "scorer_calls_delta": 1,
  "scorer_calls_total": 6,
  "tokens_in": 14200,
  "tokens_out": 2800,
  "adr_id": "ADR-002",
  "created_at": "2026-11-21T00:05:10Z",
  "finished_at": "2026-11-21T00:06:18Z"
}
```
*Allowed `provenance`:* `local_dev | validation_val96 | promotion_gate | holdout | logged_measurement | unverified_claim`.
*Allowed `governance_stage`:* `proposed | locally_measured | statistically_verified | lead_approved | integrated`.

### C. Structured Research Event Stream (`shared/events.jsonl`)
```json
{
  "event_id": "evt-0042",
  "ts": "2026-11-21T00:06:18Z",
  "type": "regression_detected",
  "agent_id": "agent-a",
  "exp_id": "exp-014",
  "source": "challenge/autoresearch/shared/experiments.jsonl",
  "summary": "Header fix gained +0.071 overall, regressed table_012 (-0.042 TEDS)",
  "rationale": "Over-split single-row wrapped header on grid table",
  "error_classes": ["collapsed-header-row"],
  "tids": ["table_012"],
  "payload": {"delta_final": 0.071, "regressed_tids": ["table_012"]}
}
```
*Types:* `hypothesis_started | patch_created | benchmark_started | benchmark_finished | regression_detected | adr_submitted | promotion_gate_checked | change_accepted | change_rejected | baseline_updated`.

### D. Promotion Gate Proposals (`shared/proposals/<prop_id>.json`) & ADRs (`shared/adr/ADR-NNN.md`)
```json
{
  "proposal_id": "prop-009",
  "exp_id": "exp-014",
  "baseline_exp_id": "baseline-tess-001",
  "agent_id": "agent-a",
  "state": "rejected",
  "governance_stage": "statistically_verified",
  "dataset": "promotion_120",
  "provenance": "promotion_gate",
  "delta_final": 0.012,
  "ci95": [-0.004, 0.029],
  "sign_test_p": 0.3125,
  "n_improved": 3,
  "n_regressed": 1,
  "regressed_tids": ["table_012"],
  "max_tier_drop": -0.018,
  "adr_id": "ADR-002",
  "decided_by": "claude-research-lead",
  "rationale": "3:1 gain/loss not significant (p=0.3125); CI95 crosses zero.",
  "decided_at": "2026-11-21T00:07:05Z"
}
```

### E. Optional Real Pixel Coordinates (`<pred_dir>/<tid>.coords.json` or `bbox` on `cells.json`)
Only written when a model/TSR genuinely produces pixel boxes (never fabricated):
```json
{
  "table_bbox": [60, 60, 810, 540],
  "row_edges": [60, 102, 145],
  "col_edges": [60, 210, 340],
  "cells": [{"r": 0, "c": 0, "rs": 1, "cs": 1, "bbox": [60, 60, 210, 102]}]
}
```
