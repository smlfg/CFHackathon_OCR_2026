"""Fast local loop on the OPEN sample (96 tables, ~10 s):  python quick_eval.py
Runs predict.py on sample/images, scores with the official evaluate.py / eval_qa.py (tools/),
prints paired dFINAL vs sample/baseline_preds and every cell that changed. Free, unlimited."""
import json, subprocess, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H / "tools"))
import evaluate as ev, eval_qa as qa  # noqa: E402

def rows(pred):
    out = []
    for e in json.loads((H / "sample/manifest.json").read_text()):
        g = (H / "sample/gt" / e["id"] / "table.html").read_text(); p = ev.load_prediction(pred, e["id"])
        qs = json.loads((H / "sample/gt" / e["id"] / "qa.json").read_text()); grid = qa.load_grid(pred, e["id"])
        out.append(dict(e, teds=ev.teds(g, p) if p else 0.0, ok=sum(qa.grade_one(q, qa.auto_answer(q, grid)) for q in qs),
                        nq=len(qs), g=g, p=p or ""))
    return out

def final(rs):
    t = {}
    for r in rs: t.setdefault(r["tier"], []).append(r["teds"])
    return ev.final_score(ev.tier_weighted({k: sum(v) / len(v) for k, v in t.items()}), sum(r["ok"] for r in rs) / sum(r["nq"] for r in rs))

out = Path(tempfile.mkdtemp(prefix="qe_"))
subprocess.run([sys.executable, str(H / "predict.py"), str(H / "sample/images"), str(out)], check=True, capture_output=True)
A, B = rows(H / "sample/baseline_preds"), rows(out)
print(f"dFINAL {final(B) - final(A):+.4f}  (baseline {final(A):.4f} -> {final(B):.4f})  "
      f"better {sum(b['teds'] > a['teds'] + 1e-9 for a, b in zip(A, B))} worse {sum(b['teds'] < a['teds'] - 1e-9 for a, b in zip(A, B))}  QA {sum(b['ok'] - a['ok'] for a, b in zip(A, B)):+d}")
n = 0
for a, b in zip(A, B):
    ga, pa, pb = ev.html_to_grid_cells(a["g"]), ev.html_to_grid_cells(a["p"]), ev.html_to_grid_cells(b["p"])
    gm = {(x, y): t for x, y, t in ga}; am = {(x, y): t for x, y, t in pa}
    for x, y, t in sorted(pb - pa):
        if n < 20:
            print(f"  {a['id']} {a['tier']} {a['style']} r{x}c{y}: gt={gm.get((x, y))!r} base={am.get((x, y))!r} new={t!r} {'FIXED' if gm.get((x, y)) == t else 'BROKE' if am.get((x, y)) == gm.get((x, y)) else 'still-wrong'}")
        n += 1
print(f"{n} changed cells")
