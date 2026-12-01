"""Paired comparison A (baseline) vs B (candidate) on the same images, official metric functions only.
    paired.py --gt DIR --a PRED_A --b PRED_B --out report.json [--reg errors.jsonl]
FINAL is recomputed from per-table TEDS + QA exactly like score_all.score_team; bootstrap resamples
tables within tier x style (10 000 draws, numpy only)."""
import argparse, json, sys
from pathlib import Path
import numpy as np

ROOT = Path("/Users/samuelfleig/Projects/01_WORK/tablesalt"); sys.path.insert(0, str(ROOT))
import evaluate as ev, eval_qa as qa  # noqa: E402

def per_table(gt, pred):
    rows = []
    for e in json.loads((gt / "manifest.json").read_text()):
        g = (gt / e["id"] / "gt" / "table.html").read_text(); p = ev.load_prediction(pred, e["id"])
        grid, qs = qa.load_grid(pred, e["id"]), json.loads((gt / e["id"] / "gt" / "qa.json").read_text())
        rows.append(dict(id=e["id"], tier=e["tier"], style=e["style"], teds=ev.teds(g, p) if p else 0.0,
                         qa_ok=sum(qa.grade_one(q, qa.auto_answer(q, grid)) for q in qs), qa_n=len(qs), gt=g, pred=p or ""))
    return rows

def final(rows, idx=None):
    idx = range(len(rows)) if idx is None else idx
    tiers, ok, n = {}, 0, 0
    for i in idx:
        tiers.setdefault(rows[i]["tier"], []).append(rows[i]["teds"]); ok += rows[i]["qa_ok"]; n += rows[i]["qa_n"]
    return ev.final_score(ev.tier_weighted({t: sum(v) / len(v) for t, v in tiers.items()}), ok / max(n, 1))

def main():
    ap = argparse.ArgumentParser(); [ap.add_argument(f"--{k}", required=k != "reg") for k in ("gt", "a", "b", "out", "reg")]
    a = ap.parse_args(); gt = Path(a.gt)
    A, B = per_table(gt, Path(a.a)), per_table(gt, Path(a.b))
    strata = {}
    for i, r in enumerate(A): strata.setdefault((r["tier"], r["style"]), []).append(i)
    rng, boot = np.random.default_rng(0), []
    for _ in range(10000):
        idx = [j for s in strata.values() for j in rng.choice(s, len(s))]
        boot.append(final(B, idx) - final(A, idx))
    d = [b["teds"] - x["teds"] for x, b in zip(A, B)]
    slice_ = lambda key: {k: round(float(np.mean([d[i] for i, r in enumerate(A) if r[key] == k])), 4)
                          for k in sorted({r[key] for r in A})}
    flips = [dict(id=x["id"], tier=x["tier"], style=x["style"], a=round(x["teds"], 4), b=round(b["teds"], 4))
             for x, b in zip(A, B) if b["teds"] - x["teds"] < -0.05 or (x["teds"] == 1.0 and b["teds"] < 1.0)]
    gains = sum(1 for x, b in zip(A, B) if b["teds"] - x["teds"] > 1e-9)
    rep = dict(gt=str(gt), n=len(A), final_a=round(final(A), 4), final_b=round(final(B), 4),
               delta=round(final(B) - final(A), 4), ci95=[round(float(np.percentile(boot, q)), 4) for q in (2.5, 97.5)],
               p_le0=round(float(np.mean(np.array(boot) <= 0)), 4), per_tier=slice_("tier"), per_style=slice_("style"),
               improved=gains, worsened=sum(1 for v in d if v < -1e-9), negative_flips=flips,
               qa_delta=sum(b["qa_ok"] - x["qa_ok"] for x, b in zip(A, B)))
    Path(a.out).write_text(json.dumps(rep, indent=1)); print(json.dumps({k: v for k, v in rep.items() if k != "negative_flips"}))
    if a.reg:  # error registry: one line per differing cell, candidate B vs GT
        with open(a.reg, "w") as f:
            for r in B:
                g, p = ev.html_to_grid_cells(r["gt"]), ev.html_to_grid_cells(r["pred"])
                pp = {(x, y): t for x, y, t in p}
                for x, y, t in sorted(g - p):
                    f.write(json.dumps(dict(id=r["id"], tier=r["tier"], style=r["style"], r=x, c=y, gt=t,
                                            pred=pp.get((x, y)), cls="text" if (x, y) in pp else "structural-shift")) + "\n")

if __name__ == "__main__":
    main()
