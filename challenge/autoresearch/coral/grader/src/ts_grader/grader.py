"""Line A (tesseract-pipeline) CORAL adapter. Runs the agent's predict.py on the private images of the
current round, scores with the official score_all (unchanged) and reports the PAIRED delta against the
frozen baseline predictions of the same images. Eval k uses round k // per_round. Ledger = 1 line/eval."""
import json, resource, shutil, subprocess, tempfile, time
from pathlib import Path

from coral.grader import TaskGrader

SHARED = "/Users/samuelfleig/Projects/01_WORK/tablesalt/challenge/autoresearch/shared"


class Grader(TaskGrader):
    def evaluate(self):
        a, priv = self.args, Path(self.private_dir)
        ledger = priv / "ledger.jsonl"
        used = sum(1 for _ in ledger.open()) if ledger.exists() else 0
        if used >= int(a["budget"]):
            return self.fail(f"budget exhausted: {used}/{a['budget']} evaluations")
        rnd = a["rounds"][min(used // int(a["per_round"]), len(a["rounds"]) - 1)]
        gt, base = priv / rnd["dataset"], priv / rnd["baseline"]
        manifest = json.loads((gt / "manifest.json").read_text())
        tag = f"{a['axis']}_{used + 1:02d}"
        tmp = Path(tempfile.mkdtemp(prefix="ts_"))
        images, preds = tmp / "images", priv / "preds" / tag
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
        rep_path = priv / "paired" / f"{tag}.json"
        rep_path.parent.mkdir(exist_ok=True)
        pr = subprocess.run([a["scorer_python"], f"{SHARED}/paired.py", "--gt", str(gt), "--a", str(base),
                             "--b", str(preds), "--out", str(rep_path)], capture_output=True, text=True)
        if pr.returncode != 0:
            return self.fail(f"paired scorer failed: {pr.stderr[-400:]}")
        rep = json.loads(rep_path.read_text())
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=self.codebase_path,
                                capture_output=True, text=True).stdout.strip()
        n = len(manifest)
        row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "tag": tag, "axis": a["axis"], "commit": commit,
               "round": rnd["name"], "dataset": rnd["dataset"], "n_tables": n,
               **{k: rep[k] for k in ("final_a", "final_b", "delta", "ci95", "per_tier", "per_style",
                                      "improved", "worsened", "qa_delta")},
               "n_negative_flips": len(rep["negative_flips"]), "wall_s": round(wall, 1),
               "s_per_table": round(wall / n, 2),
               "cpu_s": round((after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime), 1),
               "max_rss_mb": round(after.ru_maxrss / 2**20), "eval_no": used + 1, "budget": int(a["budget"])}
        with ledger.open("a") as f:
            f.write(json.dumps(row) + "\n")
        shutil.rmtree(tmp, ignore_errors=True)
        tiers = " ".join(f"{k}:{v:+.4f}" for k, v in rep["per_tier"].items())
        styles = " ".join(f"{k}:{v:+.4f}" for k, v in rep["per_style"].items())
        msg = (f"{rnd['name']}: paired dFINAL {rep['delta']:+.4f} vs baseline {rep['final_a']:.4f} "
               f"(95% CI {rep['ci95'][0]:+.4f}..{rep['ci95'][1]:+.4f}) | dTEDS per tier {tiers} | per style "
               f"{styles} | tables better {rep['improved']} / worse {rep['worsened']} of {n} | QA answers "
               f"{rep['qa_delta']:+d} | {row['s_per_table']} s/table | eval {used + 1}/{a['budget']}")
        return self.score(rep["delta"], explanation=msg, metadata=row)
