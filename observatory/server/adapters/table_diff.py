"""Single-Source-of-Truth scoring & cell-level diff engine using repo evaluate.py and eval_qa.py."""
from __future__ import annotations

import importlib.util
import json
import math
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from lxml import html as lxml_html

_SCORER_CACHE: dict[Path, tuple[Any, Any]] = {}
_DIFF_CACHE: dict[tuple[Any, ...], Any] = {}

_DASH_RE = re.compile(r"^[-–—―−]+$")
_NUM_CHECK_RE = re.compile(r"^\(?-?\d+(?:[., ]\d+)*\)?(?:\s*(?:%|€|kg|ms))?$")


def load_official_scorers(repo_root: Path) -> tuple[Any, Any]:
    """Import evaluate.py and eval_qa.py directly from repo_root without modifying them."""
    root = repo_root.resolve()
    if root in _SCORER_CACHE:
        return _SCORER_CACHE[root]

    def _imp(name: str):
        path = root / f"{name}.py"
        spec = importlib.util.spec_from_file_location(f"_ts_official_{name}_{abs(hash(root))}", path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Could not load official scorer {path}")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    ev = _imp("evaluate")
    qa = _imp("eval_qa")
    _SCORER_CACHE[root] = (ev, qa)
    return ev, qa


def parse_html_grid(html_str: str | None, ev: Any) -> tuple[list[dict[str, Any]], int, int]:
    """Parse HTML table tracking `occupied` cells (fixes gallery.py rowspan bug)."""
    if not html_str:
        return [], 0, 0
    try:
        root = lxml_html.fromstring(html_str)
        tables = root.xpath("//table")
        if not tables:
            return [], 0, 0
    except Exception:
        return [], 0, 0

    occ: set[tuple[int, int]] = set()
    cells: list[dict[str, Any]] = []
    for r, tr in enumerate(tables[0].xpath(".//tr")):
        c = 0
        for td in tr.xpath("./td|./th"):
            while (r, c) in occ:
                c += 1
            rs = ev.span(td.get("rowspan", 1))
            cs = ev.span(td.get("colspan", 1))
            txt = ev.norm_text("".join(td.itertext()))
            tag = td.tag.lower() if isinstance(td.tag, str) else "td"
            cells.append({"r": r, "c": c, "rs": rs, "cs": cs, "text": txt, "tag": tag})
            for dr in range(rs):
                for dc in range(cs):
                    occ.add((r + dr, c + dc))
            c += cs
    if not cells:
        return [], 0, 0
    nrows = max(x["r"] + x["rs"] for x in cells)
    ncols = max(x["c"] + x["cs"] for x in cells)
    return cells, nrows, ncols


def _is_dash(s: str) -> bool:
    return bool(_DASH_RE.fullmatch((s or "").strip()))


def _is_num(s: str) -> bool:
    t = (s or "").strip()
    return bool(t and any(ch.isdigit() for ch in t) and _NUM_CHECK_RE.fullmatch(t))


def _digits_only(s: str) -> str:
    return re.sub(r"[^0-9]", "", s or "")


def _read_real_coords(pred_dir: Path, tid: str) -> dict[str, Any] | None:
    """Return real bbox/edge coordinates ONLY if actually persisted on disk. Never fabricate."""
    coords_file = pred_dir / f"{tid}.coords.json"
    if coords_file.exists():
        try:
            obj = json.loads(coords_file.read_text(encoding="utf-8"))
            if isinstance(obj, dict) and (obj.get("cells") or obj.get("table_bbox") or obj.get("row_edges")):
                return obj
        except Exception:
            pass
    json_pred = pred_dir / f"{tid}.json"
    if json_pred.exists():
        try:
            data = json.loads(json_pred.read_text(encoding="utf-8"))
            if isinstance(data, list) and any(isinstance(c, dict) and ("bbox" in c or "box" in c) for c in data):
                boxes = [
                    {
                        "r": c.get("r"),
                        "c": c.get("c"),
                        "rs": c.get("rs", 1),
                        "cs": c.get("cs", 1),
                        "bbox": c.get("bbox") or c.get("box"),
                    }
                    for c in data
                    if isinstance(c, dict) and (c.get("bbox") or c.get("box"))
                ]
                if boxes:
                    return {"cells": boxes}
        except Exception:
            pass
    return None


def _dir_sig(d: Path | None) -> tuple[str, float]:
    if d is None or not d.exists():
        return ("none", 0.0)
    try:
        mtimes = [p.stat().st_mtime for p in d.glob("table_*")]
        return (str(d), max(mtimes, default=d.stat().st_mtime))
    except Exception:
        return (str(d), 0.0)


def _table_error_tags(
    gt_cells: list[dict[str, Any]],
    pred_cells: list[dict[str, Any]],
    gt_rows: int,
    gt_cols: int,
    pred_rows: int,
    pred_cols: int,
) -> list[str]:
    tags: set[str] = set()
    if not pred_cells:
        return ["missing-table"]
    if pred_rows != gt_rows:
        tags.add("collapsed-header-row")
    if pred_cols != gt_cols:
        tags.add("structure")
    gt_map = {(c["r"], c["c"]): c for c in gt_cells}
    pr_map = {(c["r"], c["c"]): c for c in pred_cells}

    # Missing corner rowspan=2
    if (0, 0) in gt_map and gt_map[(0, 0)]["rs"] == 2 and gt_map[(0, 0)]["text"] == "":
        p00 = pr_map.get((0, 0))
        p10 = pr_map.get((1, 0))
        if p00 and p00["rs"] == 1 and p00["text"] == "" and p10 and p10["text"] == "":
            tags.add("missing-corner-rowspan2")

    # Illegal numeric colspan in body
    for c in pred_cells:
        if c["r"] >= 1 and c["cs"] > 1 and _is_num(c["text"]):
            tags.add("illegal-numeric-colspan")

    # Split placeholder colspan=2
    for gc in gt_cells:
        if gc["cs"] == 2 and gc["r"] >= 1 and not _is_num(gc["text"]):
            pc = pr_map.get((gc["r"], gc["c"]))
            if pc is None or pc["cs"] != 2:
                tags.add("split-placeholder")

    # Cell text / dash / number format comparisons
    for key, gc in gt_map.items():
        pc = pr_map.get(key)
        if pc is None:
            if gc["text"] == "":
                tags.add("empty-cell")
            continue
        gt_t, pr_t = gc["text"], pc["text"]
        if gt_t != pr_t:
            if _is_dash(gt_t) and _is_dash(pr_t):
                tags.add("unicode-dash")
            elif _is_num(gt_t) and _is_num(pr_t):
                if _digits_only(gt_t) == _digits_only(pr_t):
                    tags.add("number-format")
                else:
                    tags.add("text")
            elif gt_t == "" or pr_t == "":
                tags.add("empty-cell")
            else:
                tags.add("text")
    return sorted(tags)


def _annotate_grid_cells(
    gt_cells: list[dict[str, Any]],
    pred_cells: list[dict[str, Any]],
    base_cells: list[dict[str, Any]] | None,
    gt_rows: int,
    pred_rows: int,
) -> list[dict[str, Any]]:
    gt_origin = {(c["r"], c["c"]): c for c in gt_cells}
    gt_by_row: dict[int, dict[int, str]] = defaultdict(dict)
    for c in gt_cells:
        gt_by_row[c["r"]][c["c"]] = c["text"]
    base_origin = {(c["r"], c["c"]): c for c in base_cells} if base_cells else {}
    header_collapse = pred_rows < gt_rows

    annotated: list[dict[str, Any]] = []
    for cell in pred_cells:
        r, c, rs, cs, txt = cell["r"], cell["c"], cell["rs"], cell["cs"], cell["text"]
        flags: list[str] = []
        gt_match = gt_origin.get((r, c))

        if gt_match is None:
            flags.append("alignment_shift" if any(v == txt and txt for v in gt_by_row.get(r, {}).values()) else "missing_cell")
        else:
            if gt_match["rs"] != rs or gt_match["cs"] != cs:
                flags.append("span_error")
            gt_txt = gt_match["text"]
            if gt_txt != txt:
                if _is_dash(gt_txt) and _is_dash(txt):
                    flags.append("dash_only")
                elif _is_num(gt_txt) and _is_num(txt) and _digits_only(gt_txt) == _digits_only(txt):
                    flags.append("number_format")
                elif gt_txt == "" or txt == "":
                    flags.append("empty_cell")
                elif txt and any(oc != c and ov == txt for oc, ov in gt_by_row.get(r, {}).items()):
                    flags.append("alignment_shift")
                else:
                    flags.append("text_error")

        if header_collapse and r <= 1:
            flags.append("collapsed_header")

        # Baseline comparison per cell
        if base_origin:
            bc = base_origin.get((r, c))
            base_ok = (
                bc is not None
                and gt_match is not None
                and bc["text"] == gt_match["text"]
                and bc["rs"] == gt_match["rs"]
                and bc["cs"] == gt_match["cs"]
            )
            cand_ok = (
                gt_match is not None
                and txt == gt_match["text"]
                and rs == gt_match["rs"]
                and cs == gt_match["cs"]
            )
            if base_ok and not cand_ok:
                flags.append("regression")
            elif not base_ok and cand_ok:
                flags.append("fixed")

        status = "ok" if not [f for f in flags if f != "fixed"] else "bad"
        annotated.append({
            **cell,
            "gt_text": gt_match["text"] if gt_match else None,
            "gt_rs": gt_match["rs"] if gt_match else None,
            "gt_cs": gt_match["cs"] if gt_match else None,
            "status": status,
            "flags": flags,
        })
    return annotated


def inspect_table(
    repo_root: Path,
    dataset_name: str,
    tid: str,
    candidate_dir: Path,
    baseline_dir: Path | None = None,
) -> dict[str, Any]:
    ev, qa = load_official_scorers(repo_root)
    gt_dir = repo_root / "data" / dataset_name
    manifest = json.loads((gt_dir / "manifest.json").read_text(encoding="utf-8"))
    entry = next((e for e in manifest if e["id"] == tid), None)
    if entry is None:
        raise KeyError(f"Unknown table {dataset_name}/{tid}")

    gt_html = (gt_dir / tid / "gt" / "table.html").read_text(encoding="utf-8")
    qas = json.loads((gt_dir / tid / "gt" / "qa.json").read_text(encoding="utf-8"))

    pred_html = ev.load_prediction(candidate_dir, tid)
    base_html = ev.load_prediction(baseline_dir, tid) if baseline_dir else None

    gt_cells, gt_rows, gt_cols = parse_html_grid(gt_html, ev)
    pred_cells, pred_rows, pred_cols = parse_html_grid(pred_html, ev)
    base_cells, base_rows, base_cols = parse_html_grid(base_html, ev) if base_html else ([], 0, 0)

    pred_teds = round(ev.teds(gt_html, pred_html, False), 4) if pred_html else 0.0
    pred_teds_s = round(ev.teds(gt_html, pred_html, True), 4) if pred_html else 0.0
    pred_f1 = round(ev.cell_f1(gt_html, pred_html), 4) if pred_html else 0.0

    base_teds = round(ev.teds(gt_html, base_html, False), 4) if base_html else None
    base_teds_s = round(ev.teds(gt_html, base_html, True), 4) if base_html else None
    base_f1 = round(ev.cell_f1(gt_html, base_html), 4) if base_html else None

    pred_grid_qa = qa.load_grid(candidate_dir, tid)
    base_grid_qa = qa.load_grid(baseline_dir, tid) if baseline_dir else None
    qa_details: list[dict[str, Any]] = []
    qa_pass = 0
    base_qa_pass = 0
    for idx, q in enumerate(qas):
        p_ans = qa.auto_answer(q, pred_grid_qa)
        p_ok = bool(qa.grade_one(q, p_ans))
        qa_pass += int(p_ok)
        b_ans = qa.auto_answer(q, base_grid_qa) if baseline_dir else None
        b_ok = bool(qa.grade_one(q, b_ans)) if baseline_dir else None
        if b_ok:
            base_qa_pass += 1
        qa_details.append({
            "index": idx,
            "type": q.get("type"),
            "question": q.get("question"),
            "expected": q.get("answer"),
            "pred_answer": p_ans,
            "passed": p_ok,
            "baseline_answer": b_ans,
            "baseline_passed": b_ok,
            "regression": bool(b_ok and not p_ok),
        })

    annotated_pred = _annotate_grid_cells(gt_cells, pred_cells, base_cells or None, gt_rows, pred_rows)
    annotated_base = _annotate_grid_cells(gt_cells, base_cells, None, gt_rows, base_rows) if base_cells else []
    annotated_gt = [{**c, "status": "gt", "flags": []} for c in gt_cells]
    error_tags = _table_error_tags(gt_cells, pred_cells, gt_rows, gt_cols, pred_rows, pred_cols)

    coords = _read_real_coords(candidate_dir, tid)
    return {
        "dataset": dataset_name,
        "tid": tid,
        "tier": entry["tier"],
        "style": entry["style"],
        "has_spans": entry.get("has_spans", False),
        "image_url": f"/api/images/{dataset_name}/{tid}",
        "has_coords": coords is not None,
        "coords": coords,
        "gt": {"rows": gt_rows, "cols": gt_cols, "cells": annotated_gt, "html": gt_html},
        "candidate": {
            "rows": pred_rows,
            "cols": pred_cols,
            "cells": annotated_pred,
            "html": pred_html or "",
            "teds": pred_teds,
            "teds_s": pred_teds_s,
            "cell_f1": pred_f1,
            "qa_pass": qa_pass,
            "qa_total": len(qas),
        },
        "baseline": {
            "rows": base_rows,
            "cols": base_cols,
            "cells": annotated_base,
            "html": base_html or "",
            "teds": base_teds,
            "teds_s": base_teds_s,
            "cell_f1": base_f1,
            "qa_pass": base_qa_pass if baseline_dir else None,
            "qa_total": len(qas),
        } if baseline_dir else None,
        "delta_teds": round(pred_teds - base_teds, 4) if base_teds is not None else None,
        "qa_details": qa_details,
        "error_tags": error_tags,
    }


def _score_dir_per_table(repo_root: Path, dataset_name: str, pred_dir: Path) -> list[dict[str, Any]]:
    cache_key = ("score_dir", str(repo_root.resolve()), dataset_name, _dir_sig(pred_dir))
    if cache_key in _DIFF_CACHE:
        return _DIFF_CACHE[cache_key]

    ev, qa = load_official_scorers(repo_root)
    gt_dir = repo_root / "data" / dataset_name
    manifest = json.loads((gt_dir / "manifest.json").read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = []
    for e in manifest:
        tid = e["id"]
        gt_html = (gt_dir / tid / "gt" / "table.html").read_text(encoding="utf-8")
        qas = json.loads((gt_dir / tid / "gt" / "qa.json").read_text(encoding="utf-8"))
        pred_html = ev.load_prediction(pred_dir, tid)
        gt_cells, gt_r, gt_c = parse_html_grid(gt_html, ev)
        pr_cells, pr_r, pr_c = parse_html_grid(pred_html, ev)

        if pred_html:
            t = ev.teds(gt_html, pred_html, False)
            ts = ev.teds(gt_html, pred_html, True)
            f1 = ev.cell_f1(gt_html, pred_html)
            grid = qa.load_grid(pred_dir, tid)
            ok = sum(1 for q in qas if qa.grade_one(q, qa.auto_answer(q, grid)))
        else:
            t = ts = f1 = 0.0
            ok = 0
        tags = _table_error_tags(gt_cells, pr_cells, gt_r, gt_c, pr_r, pr_c)
        rows.append({
            "tid": tid,
            "tier": e["tier"],
            "style": e["style"],
            "has_spans": e.get("has_spans", False),
            "teds": t,
            "teds_s": ts,
            "cell_f1": f1,
            "qa_ok": ok,
            "qa_n": len(qas),
            "gt_shape": [gt_r, gt_c],
            "pred_shape": [pr_r, pr_c],
            "error_tags": tags,
        })
    _DIFF_CACHE[cache_key] = rows
    return rows


def _sign_test_one_sided(wins: int, losses: int) -> float | None:
    n = wins + losses
    if n == 0:
        return None
    # Exact binomial P(X >= wins | p=0.5)
    total = 0.0
    for k in range(wins, n + 1):
        total += math.comb(n, k) * (0.5 ** n)
    return round(min(1.0, total), 4)


def _aggregate_metrics(rows: list[dict[str, Any]], ev: Any) -> dict[str, Any]:
    by_tier: dict[str, list[float]] = defaultdict(list)
    by_tier_s: dict[str, list[float]] = defaultdict(list)
    f1s: list[float] = []
    q_ok = q_n = 0
    for r in rows:
        by_tier[r["tier"]].append(r["teds"])
        by_tier_s[r["tier"]].append(r["teds_s"])
        f1s.append(r["cell_f1"])
        q_ok += r["qa_ok"]
        q_n += r["qa_n"]
    tm = {t: sum(v) / len(v) for t, v in sorted(by_tier.items())}
    sm = {t: sum(v) / len(v) for t, v in sorted(by_tier_s.items())}
    tw = ev.tier_weighted(tm)
    sw = ev.tier_weighted(sm)
    qa_acc = q_ok / q_n if q_n else 0.0
    return {
        "final": round(ev.final_score(tw, qa_acc), 4),
        "teds_weighted": round(tw, 4),
        "teds_s_weighted": round(sw, 4),
        "qa_accuracy": round(qa_acc, 4),
        "qa_ok": q_ok,
        "qa_n": q_n,
        "cell_f1": round(sum(f1s) / len(f1s), 4) if f1s else 0.0,
        "per_tier": {k: round(v, 4) for k, v in tm.items()},
    }


def compare_runs(
    repo_root: Path,
    dataset_name: str,
    baseline_dir: Path,
    candidate_dir: Path,
    *,
    n_boot: int = 2000,
) -> dict[str, Any]:
    cache_key = ("compare", str(repo_root.resolve()), dataset_name, _dir_sig(baseline_dir), _dir_sig(candidate_dir))
    if cache_key in _DIFF_CACHE:
        return _DIFF_CACHE[cache_key]

    ev, _ = load_official_scorers(repo_root)
    base_rows = _score_dir_per_table(repo_root, dataset_name, baseline_dir)
    cand_rows = _score_dir_per_table(repo_root, dataset_name, candidate_dir)

    base_summary = _aggregate_metrics(base_rows, ev)
    cand_summary = _aggregate_metrics(cand_rows, ev)

    # Tier-stratified paired bootstrap over tables (unit = table, never QA question)
    tier_indices: dict[str, list[int]] = defaultdict(list)
    for idx, r in enumerate(base_rows):
        tier_indices[r["tier"]].append(idx)

    rng = np.random.default_rng(42)
    b_teds = np.array([r["teds"] for r in base_rows])
    c_teds = np.array([r["teds"] for r in cand_rows])
    b_qok = np.array([r["qa_ok"] for r in base_rows])
    c_qok = np.array([r["qa_ok"] for r in cand_rows])
    qn = np.array([r["qa_n"] for r in base_rows])

    deltas = np.empty(n_boot, dtype=np.float64)
    for b in range(n_boot):
        bt_w = ct_w = 0.0
        bq_ok = cq_ok = tot_qn = 0.0
        for tier, idxs in tier_indices.items():
            w = ev.TIER_WEIGHTS.get(tier, 0.0)
            pick = rng.choice(idxs, size=len(idxs), replace=True)
            bt_w += w * float(b_teds[pick].mean())
            ct_w += w * float(c_teds[pick].mean())
            bq_ok += float(b_qok[pick].sum())
            cq_ok += float(c_qok[pick].sum())
            tot_qn += float(qn[pick].sum())
        bf = ev.final_score(bt_w, bq_ok / tot_qn if tot_qn else 0.0)
        cf = ev.final_score(ct_w, cq_ok / tot_qn if tot_qn else 0.0)
        deltas[b] = cf - bf

    ci_lo, ci_hi = np.percentile(deltas, [2.5, 97.5])

    per_table: list[dict[str, Any]] = []
    wins = losses = ties = 0
    for br, cr in zip(base_rows, cand_rows):
        b_comb = 0.85 * br["teds"] + 0.15 * (br["qa_ok"] / br["qa_n"] if br["qa_n"] else 0.0)
        c_comb = 0.85 * cr["teds"] + 0.15 * (cr["qa_ok"] / cr["qa_n"] if cr["qa_n"] else 0.0)
        dt = round(cr["teds"] - br["teds"], 4)
        dc = round(c_comb - b_comb, 4)
        if dc > 1e-4:
            wins += 1
        elif dc < -1e-4:
            losses += 1
        else:
            ties += 1
        per_table.append({
            "tid": cr["tid"],
            "tier": cr["tier"],
            "style": cr["style"],
            "has_spans": cr["has_spans"],
            "baseline_teds": round(br["teds"], 4),
            "candidate_teds": round(cr["teds"], 4),
            "delta_teds": dt,
            "baseline_qa": f"{br['qa_ok']}/{br['qa_n']}",
            "candidate_qa": f"{cr['qa_ok']}/{cr['qa_n']}",
            "delta_combined": dc,
            "negative_flip": dc < -1e-4,
            "error_tags": cr["error_tags"],
            "gt_shape": cr["gt_shape"],
            "pred_shape": cr["pred_shape"],
        })

    negative_flips = [r for r in per_table if r["negative_flip"]]
    tier_deltas = {
        t: round(cand_summary["per_tier"].get(t, 0.0) - base_summary["per_tier"].get(t, 0.0), 4)
        for t in ("T0", "T1", "T2", "T3")
    }

    res = {
        "dataset": dataset_name,
        "n_tables": len(cand_rows),
        "baseline": base_summary,
        "candidate": cand_summary,
        "delta_final": round(cand_summary["final"] - base_summary["final"], 4),
        "delta_teds_w": round(cand_summary["teds_weighted"] - base_summary["teds_weighted"], 4),
        "delta_qa": round(cand_summary["qa_accuracy"] - base_summary["qa_accuracy"], 4),
        "delta_cell_f1": round(cand_summary["cell_f1"] - base_summary["cell_f1"], 4),
        "tier_deltas": tier_deltas,
        "ci95": [round(float(ci_lo), 4), round(float(ci_hi), 4)],
        "sign_test_p": _sign_test_one_sided(wins, losses),
        "wins": wins,
        "losses": losses,
        "ties": ties,
        "negative_flips": negative_flips,
        "per_table": per_table,
    }
    _DIFF_CACHE[cache_key] = res
    return res
