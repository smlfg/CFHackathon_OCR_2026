"""OOD check on 24 real English OCRBench-v2 tables (out/ocrbench_v2_table_en). Official evaluate.py functions only.
    ood.py run  <code_dir> <pred_out>          run predict.py of code_dir on the 24 images
    ood.py pair <pred_a> <pred_b> [--out f]   paired mean TEDS / TEDS-S / CellF1, per-table deltas
Not part of TableSalt FINAL (no QA, different distribution); reported separately as generalisation signal."""
import json, subprocess, sys
from pathlib import Path

R = Path("/Users/samuelfleig/Projects/01_WORK/tablesalt"); sys.path.insert(0, str(R))
import evaluate as ev  # noqa: E402
OB = R / "out/ocrbench_v2_table_en"
META = {str(m["id"]): m for m in json.loads((OB / "meta.json").read_text())}


def score(pred: Path):
    rows = {}
    for tid, m in META.items():
        p = ev.load_prediction(pred, tid)
        rows[tid] = dict(ds=m["dataset_name"], teds=ev.teds(m["answer"], p) if p else 0.0,
                         teds_s=ev.teds(m["answer"], p, structure_only=True) if p else 0.0,
                         f1=ev.cell_f1(m["answer"], p) if p else 0.0)
    return rows


def mean(rows, k):
    return round(sum(r[k] for r in rows.values()) / len(rows), 4)


if __name__ == "__main__":
    if sys.argv[1] == "run":
        out = Path(sys.argv[3]).resolve(); out.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(R / ".venv-lab/bin/python"), "predict.py", str(OB / "images"), str(out)],
                       cwd=sys.argv[2], check=True, capture_output=True)
    else:
        A, B = score(Path(sys.argv[2])), score(Path(sys.argv[3]))
        d = {t: round(B[t]["teds"] - A[t]["teds"], 4) for t in A}
        rep = dict(n=len(A), **{f"{k}_a": mean(A, k) for k in ("teds", "teds_s", "f1")},
                   **{f"{k}_b": mean(B, k) for k in ("teds", "teds_s", "f1")},
                   delta_teds=round(mean(B, "teds") - mean(A, "teds"), 4),
                   improved=sum(v > 1e-9 for v in d.values()), worsened=sum(v < -1e-9 for v in d.values()),
                   worst=sorted(d.items(), key=lambda x: x[1])[:3], best=sorted(d.items(), key=lambda x: -x[1])[:3])
        if "--out" in sys.argv:
            Path(sys.argv[sys.argv.index("--out") + 1]).write_text(json.dumps(rep, indent=1))
        print(json.dumps(rep))
