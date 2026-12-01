"""Line A CORAL adapter: run the agent's predict.py on private images, score with the official
score_all.py (unchanged), append one ledger line per attempt. No scoring logic of its own."""
import hashlib, json, resource, shutil, subprocess, tempfile, time
from pathlib import Path

from coral.grader import TaskGrader


def _tree_hash(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode()); h.update(p.read_bytes())
    return h.hexdigest()[:16]


class Grader(TaskGrader):
    def evaluate(self):
        a, priv = self.args, Path(self.private_dir)
        gt, ledger = priv / a["dataset"], priv / "ledger.jsonl"
        used = sum(1 for _ in ledger.open()) if ledger.exists() else 0
        if used >= int(a["budget"]):
            return self.fail(f"budget exhausted: {used}/{a['budget']} evaluations on {a['dataset']}")
        manifest = json.loads((gt / "manifest.json").read_text())
        commit = Path(self.codebase_path).name
        tmp = Path(tempfile.mkdtemp(prefix="linea_"))
        images, preds = tmp / "images", priv / "preds" / commit
        images.mkdir()
        for e in manifest:
            src = gt / e["image"]
            shutil.copy(src, images / f"{e['id']}{src.suffix}")
        shutil.rmtree(preds, ignore_errors=True)
        before, t0 = resource.getrusage(resource.RUSAGE_CHILDREN), time.time()
        try:
            run = subprocess.run([a["pipeline_python"], "predict.py", str(images), str(preds)],
                                 cwd=self.codebase_path, capture_output=True, text=True,
                                 timeout=int(a["run_timeout"]))
        except subprocess.TimeoutExpired:
            return self.fail(f"predict.py exceeded {a['run_timeout']} s")
        wall, after = time.time() - t0, resource.getrusage(resource.RUSAGE_CHILDREN)
        if run.returncode != 0:
            return self.fail(f"predict.py crashed: {run.stderr[-400:]}")
        rank = tmp / "rank.json"
        sc = subprocess.run([a["scorer_python"], a["scorer"], "--gt", str(gt), "--pred", str(preds),
                             "--out", str(rank)], capture_output=True, text=True)
        if sc.returncode != 0:
            return self.fail(f"official scorer failed: {sc.stderr[-400:]}")
        r = json.loads(rank.read_text())[0]
        n = len(manifest)
        row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "commit": commit, "dataset": a["dataset"],
               "dataset_hash": _tree_hash(gt), "n_tables": n, "final": r["final"],
               "teds_w": r["teds_weighted"], "qa": r["qa_accuracy"], "cell_f1": r["cell_f1"],
               "per_tier": r["per_tier"], "wall_s": round(wall, 1), "s_per_table": round(wall / n, 2),
               "cpu_s": round((after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime), 1),
               "max_rss_mb": round(after.ru_maxrss / 2**20), "env": a.get("env", {}),
               "eval_no": used + 1, "budget": int(a["budget"])}
        with ledger.open("a") as f:
            f.write(json.dumps(row) + "\n")
        shutil.rmtree(tmp, ignore_errors=True)
        tiers = " ".join(f"{k}:{v:.3f}" for k, v in r["per_tier"].items())
        msg = (f"FINAL {r['final']:.4f} | TEDS_w {r['teds_weighted']:.4f} | QA {r['qa_accuracy']:.4f} | "
               f"CellF1 {r['cell_f1']:.4f} | {tiers} | {row['s_per_table']} s/table | "
               f"eval {used + 1}/{a['budget']} on {a['dataset']} ({n} tables)")
        return self.score(r["final"], explanation=msg, metadata=row)
