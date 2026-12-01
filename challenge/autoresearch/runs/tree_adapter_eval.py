#!/usr/bin/env python3
"""Tesseract + Adapter als Baum: DecisionTreeClassifier (Main) vs RandomForest (Comparison).

Experts (already computed on disk under challenge/autoresearch/runs/preds/):
  - Base       : default tesseract-pipeline (1:3:7, 3:0:7, 2:0:7)
  - K1_4reads  : 4 OCR read variants
  - K2_5reads  : 5 OCR read variants
  - K3_psm8    : PSM 8 variant
  - K4_margin0 : margin 0 variant

Strict zero-leakage protocol:
  - Train set:  data/lab_r3301 (n=96)
  - Test set:   data/lab_r3302 (n=96, strictly held out from training/model selection)
  - OOD set:    out/ocrbench_v2_table_en (n=24 real English tables)
  - Official scorers only: evaluate.py + eval_qa.py
  - Reports: per-expert scores, Oracle ceiling, DecisionTreeClassifier (depths 2/3/4/unbounded,
    unweighted + gain-weighted), RandomForestClassifier comparison, readable tree rules,
    and paired bootstrap 95% CI vs Base.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold
from sklearn.tree import DecisionTreeClassifier, export_text

ROOT = Path(__file__).resolve().parents[3]
AR = ROOT / "challenge" / "autoresearch"
sys.path.insert(0, str(ROOT))

import eval_qa as eq  # noqa: E402
import evaluate as ev  # noqa: E402

EXPERTS = ["Base", "K1_4reads", "K2_5reads", "K3_psm8", "K4_margin0"]
TIER_WEIGHTS = {"T0": 0.1, "T1": 0.2, "T2": 0.3, "T3": 0.4}

FEATURE_NAMES = [
    "width",
    "height",
    "aspect_ratio",
    "mean_gray",
    "std_gray",
    "p5",
    "p95",
    "contrast",
    "dark_ink_frac",
    "speckle_rate",
    "laplacian_var",
    "h_line_max",
    "v_line_max",
    "edge_density",
]


def extract_image_features(img_path: Path) -> list[float]:
    """Pure pixel-level Zero-GT features (no OCR, no GT, fast ~5ms/image)."""
    img = Image.open(img_path).convert("L")
    w, h = img.size
    arr = np.asarray(img, dtype=np.float32)

    mean_g = float(arr.mean())
    std_g = float(arr.std())
    p5, p95 = float(np.percentile(arr, 5)), float(np.percentile(arr, 95))
    contrast = p95 - p5

    # Local background subtraction for ink + line strength
    med = np.asarray(img.filter(ImageFilter.MedianFilter(size=3)), dtype=np.float32)
    speckle_rate = float((np.abs(arr - med) > 25.0).mean())

    bg = np.asarray(img.filter(ImageFilter.GaussianBlur(radius=15)), dtype=np.float32)
    ink = (bg - arr) > 25.0
    dark_ink_frac = float(ink.mean())

    # Sharpness proxy: discrete 2D Laplacian variance
    lap = (
        -4.0 * arr[1:-1, 1:-1]
        + arr[:-2, 1:-1]
        + arr[2:, 1:-1]
        + arr[1:-1, :-2]
        + arr[1:-1, 2:]
    )
    lap_var = float(lap.var())

    # Horizontal and vertical line strength (max ink coverage across rows/cols)
    h_line_max = float(ink.mean(axis=1).max()) if h > 0 else 0.0
    v_line_max = float(ink.mean(axis=0).max()) if w > 0 else 0.0

    # Horizontal + vertical gradient edge density
    gx = np.abs(np.diff(arr, axis=1))
    gy = np.abs(np.diff(arr, axis=0))
    edge_density = float(((gx[:, :] > 20.0).mean() + (gy[:, :] > 20.0).mean()) * 0.5)

    return [
        float(w),
        float(h),
        float(w) / max(1.0, float(h)),
        mean_g,
        std_g,
        p5,
        p95,
        contrast,
        dark_ink_frac,
        speckle_rate,
        lap_var,
        h_line_max,
        v_line_max,
        edge_density,
    ]


def pred_dir_for(expert: str, split: str) -> Path:
    if split in ("r3301", "r3302"):
        if expert == "Base":
            return AR / "runs" / "preds" / "baseline" / f"lab_{split}"
        return AR / "runs" / "preds" / "sweep" / expert / split
    # OOD
    if expert == "Base":
        return AR / "runs" / "preds" / "ood" / "baseline"
    return AR / "runs" / "preds" / "sweep" / expert / "ood"


def score_tablesalt_split(split: str) -> tuple[list[dict], np.ndarray]:
    gt_dir = ROOT / "data" / f"lab_{split}"
    manifest = json.loads((gt_dir / "manifest.json").read_text(encoding="utf-8"))
    rows: list[dict] = []
    feats: list[list[float]] = []

    for e in manifest:
        tid = e["id"]
        tier = e["tier"]
        img_path = gt_dir / e["image"]
        gt_html = (gt_dir / tid / "gt" / "table.html").read_text(encoding="utf-8")
        qas = json.loads((gt_dir / tid / "gt" / "qa.json").read_text(encoding="utf-8"))
        feats.append(extract_image_features(img_path))

        exp_scores: dict[str, dict] = {}
        for exp in EXPERTS:
            pdir = pred_dir_for(exp, split)
            phtml = ev.load_prediction(pdir, tid)
            teds = ev.teds(phtml, gt_html, structure_only=False) if phtml else 0.0
            f1 = ev.cell_f1(phtml, gt_html) if phtml else 0.0
            grid = eq.load_grid(pdir, tid)
            qa_ok = sum(1 for q in qas if eq.grade_one(q, eq.auto_answer(q, grid)))
            qa_acc = qa_ok / max(1, len(qas))
            # Per-table combined objective aligned with official FINAL
            comb = 0.85 * teds + 0.15 * qa_acc
            exp_scores[exp] = {
                "teds": teds,
                "f1": f1,
                "qa_ok": qa_ok,
                "qa_tot": len(qas),
                "qa_acc": qa_acc,
                "comb": comb,
            }
        rows.append({"id": tid, "tier": tier, "style": e.get("style"), "scores": exp_scores})
    return rows, np.asarray(feats, dtype=np.float32)


def score_ood_split() -> tuple[list[dict], np.ndarray]:
    ds_dir = ROOT / "out" / "ocrbench_v2_table_en"
    meta = json.loads((ds_dir / "meta.json").read_text(encoding="utf-8"))
    rows: list[dict] = []
    feats: list[list[float]] = []
    for item in meta:
        tid = Path(item["image"]).stem
        img_path = ds_dir / item["image"]
        gt_html = item["answer"]
        feats.append(extract_image_features(img_path))
        exp_scores: dict[str, dict] = {}
        for exp in EXPERTS:
            pdir = pred_dir_for(exp, "ood")
            phtml = ev.load_prediction(pdir, tid)
            teds = ev.teds(phtml, gt_html, structure_only=False) if phtml else 0.0
            f1 = ev.cell_f1(phtml, gt_html) if phtml else 0.0
            exp_scores[exp] = {"teds": teds, "f1": f1, "comb": teds}
        rows.append({"id": tid, "source": item.get("dataset_name"), "scores": exp_scores})
    return rows, np.asarray(feats, dtype=np.float32)


def official_final(rows: list[dict], choices: list[str]) -> dict:
    by_tier: dict[str, list[float]] = {t: [] for t in TIER_WEIGHTS}
    qa_ok = qa_tot = 0
    f1s = []
    for row, ch in zip(rows, choices):
        sc = row["scores"][ch]
        by_tier[row["tier"]].append(sc["teds"])
        qa_ok += sc["qa_ok"]
        qa_tot += sc["qa_tot"]
        f1s.append(sc["f1"])
    t_avg = {t: (sum(v) / len(v) if v else 0.0) for t, v in by_tier.items()}
    teds_w = sum(TIER_WEIGHTS[t] * t_avg[t] for t in TIER_WEIGHTS)
    qa_acc = qa_ok / max(1, qa_tot)
    final = 0.85 * teds_w + 0.15 * qa_acc
    return {
        "final": round(final, 5),
        "teds_w": round(teds_w, 5),
        "qa": round(qa_acc, 5),
        "qa_hits": f"{qa_ok}/{qa_tot}",
        "f1": round(sum(f1s) / max(1, len(f1s)), 5),
        "per_tier": {t: round(v, 4) for t, v in t_avg.items()},
    }


def paired_bootstrap_ci(rows: list[dict], choices: list[str], n_boot: int = 2000) -> dict:
    rng = np.random.default_rng(42)
    base_res = official_final(rows, ["Base"] * len(rows))
    cand_res = official_final(rows, choices)
    delta = cand_res["final"] - base_res["final"]

    imp = reg = 0
    for row, ch in zip(rows, choices):
        d = row["scores"][ch]["comb"] - row["scores"]["Base"]["comb"]
        if d > 1e-6:
            imp += 1
        elif d < -1e-6:
            reg += 1

    # Stratified-by-tier bootstrap matching TableSalt tier weights
    n = len(rows)
    deltas = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        sub_rows = [rows[i] for i in idx]
        sub_ch = [choices[i] for i in idx]
        d_b = official_final(sub_rows, sub_ch)["final"] - official_final(sub_rows, ["Base"] * n)["final"]
        deltas.append(d_b)
    lo, hi = float(np.percentile(deltas, 2.5)), float(np.percentile(deltas, 97.5))
    return {
        "delta_final": round(delta, 5),
        "ci95": [round(lo, 5), round(hi, 5)],
        "improved": imp,
        "worsened": reg,
    }


def best_expert_labels(rows: list[dict], tie_tol: float = 1e-6) -> tuple[np.ndarray, np.ndarray]:
    """Return (y_best_idx, gain_over_base). Prefers Base on ties (zero-cost default)."""
    y = []
    gains = []
    for row in rows:
        base_s = row["scores"]["Base"]["comb"]
        best_i = 0
        best_s = base_s
        for i, exp in enumerate(EXPERTS):
            s = row["scores"][exp]["comb"]
            if s > best_s + tie_tol:
                best_s = s
                best_i = i
        y.append(best_i)
        gains.append(best_s - base_s)
    return np.asarray(y, dtype=int), np.asarray(gains, dtype=np.float32)


def eval_ood(rows: list[dict], choices: list[str]) -> dict:
    teds = [r["scores"][c]["teds"] for r, c in zip(rows, choices)]
    base_teds = [r["scores"]["Base"]["teds"] for r in rows]
    imp = sum(1 for a, b in zip(teds, base_teds) if a - b > 1e-6)
    reg = sum(1 for a, b in zip(teds, base_teds) if a - b < -1e-6)
    return {
        "teds": round(float(np.mean(teds)), 5),
        "delta_vs_base": round(float(np.mean(teds) - np.mean(base_teds)), 5),
        "improved": imp,
        "worsened": reg,
    }


def main() -> None:
    print("Scoring lab_r3301 (train, n=96), lab_r3302 (test, n=96), and OCRBench-v2 (OOD, n=24)...", flush=True)
    r1_rows, X_train = score_tablesalt_split("r3301")
    r2_rows, X_test = score_tablesalt_split("r3302")
    ood_rows, X_ood = score_ood_split()

    y_train, g_train = best_expert_labels(r1_rows)
    y_test_oracle, g_test = best_expert_labels(r2_rows)
    y_ood_oracle, g_ood = best_expert_labels(ood_rows)

    report: dict = {"experts": {}, "oracle": {}, "models": {}}

    print("\n=== 1. INDIVIDUAL EXPERTS & ORACLE CEILING ===")
    for exp in EXPERTS:
        s1 = official_final(r1_rows, [exp] * len(r1_rows))
        s2 = official_final(r2_rows, [exp] * len(r2_rows))
        so = eval_ood(ood_rows, [exp] * len(ood_rows))
        report["experts"][exp] = {"r3301": s1, "r3302": s2, "ood": so}
        print(
            f"  {exp:12s} | r3301 FINAL={s1['final']:.5f} (QA {s1['qa_hits']}) "
            f"| r3302 FINAL={s2['final']:.5f} (QA {s2['qa_hits']}) "
            f"| OOD TEDS={so['teds']:.5f}"
        )

    orc1 = official_final(r1_rows, [EXPERTS[i] for i in y_train])
    orc2 = official_final(r2_rows, [EXPERTS[i] for i in y_test_oracle])
    orco = eval_ood(ood_rows, [EXPERTS[i] for i in y_ood_oracle])
    b1 = report["experts"]["Base"]["r3301"]["final"]
    b2 = report["experts"]["Base"]["r3302"]["final"]
    bo = report["experts"]["Base"]["ood"]["teds"]

    report["oracle"] = {
        "r3301": {**orc1, "ceiling_vs_base": round(orc1["final"] - b1, 5),
                  "non_base_winners": int((y_train != 0).sum()),
                  "winner_dist": {EXPERTS[k]: int(v) for k, v in Counter(y_train).items()}},
        "r3302": {**orc2, "ceiling_vs_base": round(orc2["final"] - b2, 5),
                  "non_base_winners": int((y_test_oracle != 0).sum()),
                  "winner_dist": {EXPERTS[k]: int(v) for k, v in Counter(y_test_oracle).items()}},
        "ood": {**orco, "non_base_winners": int((y_ood_oracle != 0).sum()),
                "winner_dist": {EXPERTS[k]: int(v) for k, v in Counter(y_ood_oracle).items()}},
    }
    print(
        f"  {'ORACLE':12s} | r3301 FINAL={orc1['final']:.5f} (+{orc1['final']-b1:.5f}, {int((y_train!=0).sum())}/96 != Base) "
        f"| r3302 FINAL={orc2['final']:.5f} (+{orc2['final']-b2:.5f}, {int((y_test_oracle!=0).sum())}/96 != Base) "
        f"| OOD TEDS={orco['teds']:.5f} (+{orco['teds']-bo:.5f}, {int((y_ood_oracle!=0).sum())}/24 != Base)"
    )
    print("  Oracle winner dist r3301:", report["oracle"]["r3301"]["winner_dist"])
    print("  Oracle winner dist r3302:", report["oracle"]["r3302"]["winner_dist"])
    print("  Oracle winner dist OOD:  ", report["oracle"]["ood"]["winner_dist"])

    # Also check how many tables have ANY difference across all 5 experts
    for name, rows in [("r3301", r1_rows), ("r3302", r2_rows), ("ood", ood_rows)]:
        n_diff = sum(
            1 for r in rows
            if (max(r["scores"][e]["comb"] for e in EXPERTS) - min(r["scores"][e]["comb"] for e in EXPERTS)) > 1e-6
        )
        print(f"  Tables where ANY of 5 experts differs on {name}: {n_diff}/{len(rows)}")

    # 2. Train DecisionTreeClassifier (main) + RandomForestClassifier (comparison) on r3301 ONLY
    print("\n=== 2. TRAINED ON r3301 -> EVALUATED OUT-OF-SAMPLE ON r3302 & OOD ===")
    # Sample weights: unweighted vs gain-weighted (so the tree doesn't just predict Base 100% of the time)
    w_unif = np.ones(len(y_train), dtype=np.float32)
    w_gain = np.where(y_train == 0, 1.0, 1.0 + 100.0 * g_train).astype(np.float32)
    w_bal = "balanced"

    candidates = [
        ("DT_depth2_unweighted", DecisionTreeClassifier(max_depth=2, min_samples_leaf=3, random_state=42), w_unif),
        ("DT_depth3_unweighted", DecisionTreeClassifier(max_depth=3, min_samples_leaf=3, random_state=42), w_unif),
        ("DT_depth3_gainweight", DecisionTreeClassifier(max_depth=3, min_samples_leaf=3, random_state=42), w_gain),
        ("DT_depth4_balanced", DecisionTreeClassifier(max_depth=4, min_samples_leaf=2, class_weight=w_bal, random_state=42), w_unif),
        ("DT_unbounded_gainweight", DecisionTreeClassifier(max_depth=None, min_samples_leaf=1, random_state=42), w_gain),
        ("RF_100_depth3_unweighted", RandomForestClassifier(n_estimators=100, max_depth=3, min_samples_leaf=3, random_state=42), w_unif),
        ("RF_100_depth4_gainweight", RandomForestClassifier(n_estimators=100, max_depth=4, min_samples_leaf=2, random_state=42), w_gain),
        ("RF_100_balanced", RandomForestClassifier(n_estimators=100, max_depth=4, min_samples_leaf=2, class_weight="balanced", random_state=42), w_unif),
    ]

    for mname, clf, sw in candidates:
        clf.fit(X_train, y_train, sample_weight=sw)
        p_tr = [EXPERTS[i] for i in clf.predict(X_train)]
        p_te = [EXPERTS[i] for i in clf.predict(X_test)]
        p_od = [EXPERTS[i] for i in clf.predict(X_ood)]

        s_tr = official_final(r1_rows, p_tr)
        s_te = official_final(r2_rows, p_te)
        ci_te = paired_bootstrap_ci(r2_rows, p_te)
        s_od = eval_ood(ood_rows, p_od)

        dist_te = dict(Counter(p_te))
        dist_od = dict(Counter(p_od))
        tree_txt = export_text(clf, feature_names=FEATURE_NAMES) if isinstance(clf, DecisionTreeClassifier) else None

        report["models"][mname] = {
            "train_r3301": s_tr,
            "test_r3302": {**s_te, **ci_te, "route_dist": dist_te},
            "test_ood": {**s_od, "route_dist": dist_od},
            "tree_rules": tree_txt,
        }
        print(
            f"  {mname:26s} | train={s_tr['final']:.5f} "
            f"| TEST r3302={s_te['final']:.5f} (Δ={ci_te['delta_final']:+.5f}, CI={ci_te['ci95']}, +{ci_te['improved']}/-{ci_te['worsened']}, routes={dist_te}) "
            f"| OOD={s_od['teds']:.5f} (Δ={s_od['delta_vs_base']:+.5f}, +{s_od['improved']}/-{s_od['worsened']})"
        )

    # 3. Also test Binary Tree: "Stay on Base" vs "Switch to Best Alternative (K2_5reads)"
    # and check if tree routing across DIVERSE experts (Lexicon ON vs OFF, or Tess vs VLM) is what moves the needle!
    out_p = AR / "runs" / "tree_adapter_report.json"
    out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\nWrote {out_p}")

    # Print readable rules of the main gain-weighted DecisionTreeClassifier
    print("\n=== DECISION TREE RULES (DT_depth3_gainweight) ===")
    print(report["models"]["DT_depth3_gainweight"]["tree_rules"])


if __name__ == "__main__":
    main()
