"""Export real CORAL state of the line-A pilot into the Observatory data contract (DATA_CONTRACT.md §2).
Sources only: grader ledgers, paired reports, agent NOTES.md, OpenCode logs, process table. No invented status.
    export_obs.py [--loop SECONDS]"""
import json, os, subprocess, sys, time
from pathlib import Path

AR = Path("/Users/samuelfleig/Projects/01_WORK/tablesalt/challenge/autoresearch")
CORAL, SH = AR / "wt-ts/challenge/autoresearch/coral", AR / "shared"
AXES = {"A": "preprocessing", "B": "ocr+voting", "C": "structure+postprocess"}
sys.path.insert(0, str(SH)); from agent_log_lib import tokens_and_last  # noqa: E402


def atomic(p: Path, text: str):
    p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix(".tmp"); t.write_text(text); os.replace(t, p)


def once():
    exps, now = [], time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    live = subprocess.run(["pgrep", "-fl", "sandbox-exec -f /tmp/coral_agent_"], capture_output=True, text=True).stdout
    for ax, name in AXES.items():
        run = CORAL / f"ts_{ax}/results/tablesalt-ts-{ax}/latest"
        if not run.exists():
            continue
        ledger = run / ".coral/private/ledger.jsonl"
        rows = [json.loads(l) for l in ledger.open()] if ledger.exists() else []
        agents = sorted((run / "agents").glob("*"))
        notes = (agents[0] / "NOTES.md").read_text()[:4000] if agents and (agents[0] / "NOTES.md").exists() else ""
        logs = sorted((run / ".coral/public/logs").glob("*.log"))
        tok, last = tokens_and_last(logs[-1]) if logs else ({}, "")
        hb = logs[-1].stat().st_mtime if logs else 0
        running = time.time() - hb < 120  # log written in the last 2 min (sandbox-exec execs into opencode)
        atomic(SH / "agents" / f"agent-{ax}.json", json.dumps(dict(
            agent_id=f"agent-{ax}", axis=name, model="minimax-coding-plan/MiniMax-M3",
            state="patching" if running else ("completed" if rows else "idle"),
            heartbeat_ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(hb)), scorer_calls_used=len(rows),
            budget=4, tokens=tok, last_event=last[:200], hypotheses_md=notes), indent=1))
        for r in rows:
            rep = run / ".coral/private/paired" / f"{r['tag']}.json"
            flips = json.loads(rep.read_text())["negative_flips"] if rep.exists() else []
            exps.append(dict(exp_id=f"{ax}-{r['eval_no']:02d}", parent_exp_id="baseline-cd54a0c",
                             baseline_exp_id="baseline-cd54a0c", agent_id=f"agent-{ax}", line="tesseract",
                             arm="n-agent", component=name, commit=r["commit"], dataset=r["dataset"],
                             round=r["round"], provenance="local_dev", status="completed",
                             governance_stage="locally_measured",
                             metrics=dict(final=r["final_b"], final_baseline=r["final_a"], s_per_table=r["s_per_table"],
                                          cpu_s=r["cpu_s"], per_tier_delta=r["per_tier"], per_style_delta=r["per_style"]),
                             delta_final=r["delta"], ci95=r["ci95"], n_improved=r["improved"], n_regressed=r["worsened"],
                             negative_flips=flips, scorer_calls_total=r["eval_no"], finished_at=r["ts"]))
    atomic(SH / "experiments.jsonl", "".join(json.dumps(e) + "\n" for e in exps))
    atomic(SH / "status_ts.txt", now + "\n")
    return exps


if __name__ == "__main__":
    if "--loop" in sys.argv:
        while True:
            once(); time.sleep(int(sys.argv[-1]))
    print(len(once()), "experiments")
