"""Read-only adapter for TableSalt SQLite metrics, JSONL history, registry, and challenge docs."""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any


def open_sqlite_ro(path: Path) -> sqlite3.Connection | None:
    """Open SQLite strictly in read-only URI mode; return None if missing."""
    if not path.exists():
        return None
    con = sqlite3.connect(f"file:{path.resolve()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def dataset_provenance(dataset_name: str, *, adapter_flag: str = "", status: str = "ok", note: str = "") -> str:
    ds = (dataset_name or "").lower()
    if status != "ok" or adapter_flag:
        return "unverified_claim"
    if "holdout" in ds or "hidden" in ds:
        return "holdout"
    if "promo" in ds or "promotion" in ds:
        return "promotion_gate"
    if ds.startswith("val"):
        return "validation_val96"
    if ds == "dev":
        return "local_dev"
    if "logged" in note.lower():
        return "logged_measurement"
    return "local_dev"


def load_sqlite_metrics(repo_root: Path) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    db_path = repo_root / "metrics" / "metrics.sqlite"
    con = open_sqlite_ro(db_path)
    if con is None:
        return [], {}
    try:
        runs: list[dict[str, Any]] = []
        for row in con.execute("SELECT * FROM runs ORDER BY final DESC, ts DESC"):
            d = dict(row)
            meta_raw = d.get("meta") or "{}"
            try:
                d["meta_obj"] = json.loads(meta_raw)
            except Exception:
                d["meta_obj"] = {}
            d["provenance"] = dataset_provenance(
                d.get("dataset", ""),
                adapter_flag=d.get("adapter_flag") or "",
                status=d.get("status") or "ok",
            )
            runs.append(d)
        tables_by_run: dict[str, list[dict[str, Any]]] = {}
        for row in con.execute("SELECT * FROM tables ORDER BY run_id, teds ASC"):
            t = dict(row)
            tables_by_run.setdefault(t["run_id"], []).append(t)
        return runs, tables_by_run
    finally:
        con.close()


def load_runs_jsonl(repo_root: Path) -> list[dict[str, Any]]:
    path = repo_root / "metrics" / "runs.jsonl"
    if not path.exists():
        return []
    out: list[dict[str, Any]] = []
    for idx, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            obj["_line"] = idx + 1
            obj["provenance"] = dataset_provenance(
                obj.get("dataset", ""),
                adapter_flag=obj.get("adapter_flag") or "",
                status=obj.get("status") or "ok",
            )
            out.append(obj)
        except json.JSONDecodeError:
            continue
    return out


def load_models_registry(repo_root: Path) -> dict[str, Any]:
    path = repo_root / "registry" / "models.json"
    if not path.exists():
        return {"generated": None, "counts": {}, "models": []}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"generated": None, "counts": {}, "models": []}


def load_raw_meta(repo_root: Path, model_id: str, dataset: str) -> dict[str, dict[str, Any]]:
    if dataset == "dev":
        meta_path = repo_root / "raw" / model_id / "meta.json"
    else:
        meta_path = repo_root / "raw" / dataset / model_id / "meta.json"
    if not meta_path.exists():
        return {}
    try:
        rows = json.loads(meta_path.read_text(encoding="utf-8"))
        if isinstance(rows, list):
            return {r["id"]: r for r in rows if isinstance(r, dict) and "id" in r}
        if isinstance(rows, dict):
            return rows
    except Exception:
        pass
    return {}


def _parse_float_maybe(s: str) -> float | None:
    m = re.search(r"-?\d+(?:\.\d+)?", s or "")
    return float(m.group(0)) if m else None


def parse_measurements_md(repo_root: Path) -> list[dict[str, Any]]:
    path = repo_root / "challenge" / "MEASUREMENTS.md"
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        s = line.strip()
        if not s.startswith("|"):
            continue
        parts = [p.strip() for p in s.strip("|").split("|")]
        if len(parts) < 11:
            continue
        if parts[0].lower() == "date" or set(parts[0]) <= {"-"} or not any(parts):
            continue
        date, what, ds, t0, t1, t2, t3, qa, final, s_tab, who = parts[:11]
        if not what and not final:
            continue
        final_val = _parse_float_maybe(final)
        is_oracle = "oracle" in what.lower()
        prov = "validation_val96" if "val96" in ds.lower() else "local_dev"
        if "T3" in ds and "/" in ds:
            prov = "validation_val96"
        rows.append({
            "row_index": idx,
            "date": date,
            "what": what,
            "dataset": ds,
            "t0": _parse_float_maybe(t0),
            "t1": _parse_float_maybe(t1),
            "t2": _parse_float_maybe(t2),
            "t3": _parse_float_maybe(t3),
            "qa": _parse_float_maybe(qa),
            "final": final_val,
            "final_raw": final,
            "s_per_table": _parse_float_maybe(s_tab),
            "s_per_table_raw": s_tab,
            "who": who,
            "is_oracle_ceiling": is_oracle,
            "provenance": prov,
            "source": "challenge/MEASUREMENTS.md",
        })
    return rows


def parse_errors_md(repo_root: Path) -> dict[str, Any]:
    path = repo_root / "challenge" / "ERRORS.md"
    if not path.exists():
        return {"error_classes": [], "matrices": [], "top_fixes": []}
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    error_classes: list[dict[str, Any]] = []
    matrices: list[dict[str, Any]] = []
    top_fixes: list[str] = []

    section = ""
    cur_matrix: dict[str, Any] | None = None
    for line in lines:
        s = line.strip()
        if s.startswith("## "):
            section = s[3:].strip()
            if "Per tier" in section:
                cur_matrix = {"title": section, "rows": []}
                matrices.append(cur_matrix)
            else:
                cur_matrix = None
            continue
        if section.startswith("Error classes") and s.startswith("|"):
            parts = [p.strip() for p in s.strip("|").split("|")]
            if len(parts) >= 5 and parts[0].lower() != "class" and not set(parts[0]) <= {"-"}:
                cls_id = parts[0].strip("` ")
                error_classes.append({
                    "id": cls_id,
                    "definition": parts[1],
                    "cost": parts[2],
                    "typical_slice": parts[3],
                    "examples_raw": parts[4],
                    "examples": [e.strip("` ") for e in parts[4].split(",") if e.strip()],
                })
        elif cur_matrix is not None and s.startswith("|"):
            parts = [p.strip() for p in s.strip("|").split("|")]
            if len(parts) >= 4 and parts[0] in ("T0", "T1", "T2", "T3"):
                cur_matrix["rows"].append({
                    "tier": parts[0],
                    "grid": parts[1],
                    "hlines": parts[2],
                    "borderless": parts[3],
                })
        elif section.startswith("Top 3") and re.match(r"^\d+\.", s):
            top_fixes.append(s)

    return {"error_classes": error_classes, "matrices": matrices, "top_fixes": top_fixes}


def parse_adr_blocks(text: str, source: str) -> list[dict[str, Any]]:
    adrs: list[dict[str, Any]] = []
    # Match "## ADR-001 — Title (2026-11-20, status: accepted)"
    header_re = re.compile(
        r"^##\s+(ADR-\d+)\s+[—-]+\s+(.+?)\s*\(([^,]+),\s*status:\s*([^)]+)\)\s*$",
        re.M,
    )
    matches = list(header_re.finditer(text))
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        fields: dict[str, str] = {}
        cur_key: str | None = None
        for line in body.splitlines():
            if line.strip().startswith("## "):
                break
            km = re.match(r"^(Context|Options|Choice|Evidence|Revisit):\s*(.*)$", line)
            if km:
                cur_key = km.group(1).lower()
                fields[cur_key] = km.group(2).strip()
            elif cur_key is not None and line.strip():
                fields[cur_key] = (fields[cur_key] + " " + line.strip()).strip()
        exp_refs = sorted(set(re.findall(r"\bexp-\d+\b", body, re.I)))
        err_refs = sorted(set(re.findall(
            r"\b(?:unicode-dash|split-placeholder|illegal-numeric-colspan|missing-corner-rowspan2|collapsed-header-row|collapsed-header|number-format|empty-cell|text|structure)\b",
            body,
        )))
        adrs.append({
            "id": m.group(1),
            "title": m.group(2).strip(),
            "date": m.group(3).strip(),
            "status": m.group(4).strip().lower(),
            "context": fields.get("context", ""),
            "options": fields.get("options", ""),
            "choice": fields.get("choice", ""),
            "evidence": fields.get("evidence", ""),
            "revisit": fields.get("revisit", ""),
            "exp_refs": exp_refs,
            "error_refs": err_refs,
            "source": source,
        })
    return adrs


def parse_decisions_md(repo_root: Path) -> dict[str, Any]:
    path = repo_root / "challenge" / "DECISIONS.md"
    if not path.exists():
        return {"open_decisions": [], "adrs": []}
    text = path.read_text(encoding="utf-8")
    open_decisions: list[dict[str, str]] = []
    in_open = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("## Open decisions"):
            in_open = True
            continue
        if in_open and s.startswith("## "):
            in_open = False
        if in_open and s.startswith("|"):
            parts = [p.strip() for p in s.strip("|").split("|")]
            if len(parts) >= 4 and parts[0].isdigit():
                open_decisions.append({
                    "id": f"OD-{parts[0]}",
                    "question": parts[1],
                    "leaning": parts[2],
                    "status": parts[3],
                    "source": "challenge/DECISIONS.md",
                })
    adrs = parse_adr_blocks(text, "challenge/DECISIONS.md")
    return {"open_decisions": open_decisions, "adrs": adrs}


def parse_upstream_search_md(repo_root: Path) -> dict[str, Any]:
    path = repo_root / "challenge" / "autoresearch" / "UPSTREAM_SEARCH.md"
    if not path.exists():
        return {"decided": [], "open": [], "mission_id": None}
    text = path.read_text(encoding="utf-8")
    mission_m = re.search(r"M-\d{8}T\d{6}-[0-9a-f]+", text)
    decided: list[dict[str, str]] = []
    open_qs: list[dict[str, str]] = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("|"):
            parts = [p.strip() for p in s.strip("|").split("|")]
            if len(parts) >= 3:
                code = parts[0].strip("` *")
                if re.fullmatch(r"D\d+", code):
                    decided.append({"id": code, "topic": parts[1], "decision": parts[2]})
                elif re.fullmatch(r"O\d+", code):
                    open_qs.append({"id": code, "topic": parts[1], "status": parts[2]})
    return {
        "mission_id": mission_m.group(0) if mission_m else None,
        "decided": decided,
        "open": open_qs,
    }


def _has_predictions(d: Path) -> bool:
    if not d.exists() or not d.is_dir():
        return False
    return any(d.glob("table_*.html")) or any(d.glob("table_*.json"))


def discover_prediction_sets(repo_root: Path) -> dict[str, list[dict[str, Any]]]:
    """Discover all valid prediction directories on disk per dataset."""
    out: dict[str, list[dict[str, Any]]] = {"dev": [], "val96": []}
    seen: set[tuple[str, str]] = set()

    def add(ds: str, pred_id: str, label: str, path: Path, kind: str) -> None:
        key = (ds, pred_id)
        if key in seen or not _has_predictions(path):
            return
        seen.add(key)
        out.setdefault(ds, []).append({
            "id": pred_id,
            "label": label,
            "dataset": ds,
            "path": str(path),
            "rel_path": str(path.relative_to(repo_root)) if path.is_relative_to(repo_root) else str(path),
            "kind": kind,
        })

    # 1. Pipeline predictions
    pred_root = repo_root / "predictions"
    if pred_root.exists():
        for child in sorted(pred_root.iterdir()):
            if not child.is_dir():
                continue
            if child.name == "val96":
                for sub in sorted(child.iterdir()):
                    add("val96", sub.name, sub.name, sub, "vlm_pipeline")
            elif child.name not in ("val", "train"):
                add("dev", child.name, child.name, child, "vlm_pipeline")

    # 2. Standalone baselines & experiments
    standalone = [
        ("dev", "predictions_tess", "Tesseract floor (dev)", repo_root / "predictions_tess", "baseline"),
        ("dev", "pred_tatr_tess", "TATR + Tesseract (dev)", repo_root / "pred_tatr_tess", "experiment"),
        ("dev", "tatr_dn", "TATR structure oracle (dev)", repo_root / "out" / "tatr_dn", "oracle"),
        ("dev", "pred_paddle", "pred_paddle (dev)", repo_root / "pred_paddle", "vlm_pipeline"),
        ("dev", "workspace-a", "Autoresearch Workspace A (dev)", repo_root / "challenge" / "autoresearch" / "workspaces" / "a" / "pred", "autoresearch_ws"),
        ("dev", "workspace-b", "Autoresearch Workspace B (dev)", repo_root / "challenge" / "autoresearch" / "workspaces" / "b" / "pred", "autoresearch_ws"),
        ("dev", "workspace-c", "Autoresearch Workspace C (dev)", repo_root / "challenge" / "autoresearch" / "workspaces" / "c" / "pred", "autoresearch_ws"),
    ]
    for ds, pid, lbl, p, kind in standalone:
        add(ds, pid, lbl, p, kind)

    return out
