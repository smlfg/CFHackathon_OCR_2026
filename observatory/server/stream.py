"""Server-Sent Events (SSE) real-time watcher over read-only repo files and host signals."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import AsyncGenerator

from .adapters.autoresearch import load_autoresearch_state
from .adapters.runtime import probe_runtime
from .config import ObservatoryConfig


def _snapshot_signature(cfg: ObservatoryConfig) -> tuple:
    """Compute lightweight filesystem mtime fingerprint across watched repo artifacts."""
    root = cfg.repo_root
    targets = [
        root / "metrics" / "metrics.sqlite",
        root / "metrics" / "runs.jsonl",
        root / "challenge" / "MEASUREMENTS.md",
        root / "challenge" / "ERRORS.md",
        root / "challenge" / "DECISIONS.md",
        root / "challenge" / "autoresearch" / "UPSTREAM_SEARCH.md",
        root / "challenge" / "autoresearch" / "shared" / "experiments.jsonl",
        root / "challenge" / "autoresearch" / "shared" / "events.jsonl",
    ]
    mtimes: list[tuple[str, float]] = []
    for p in targets:
        try:
            mtimes.append((p.name, p.stat().st_mtime))
        except OSError:
            mtimes.append((p.name, 0.0))
    for folder in (
        root / "challenge" / "autoresearch" / "shared" / "agents",
        root / "challenge" / "autoresearch" / "shared" / "proposals",
        root / "challenge" / "autoresearch" / "shared" / "adr",
        root / "challenge" / "autoresearch" / "runs",
    ):
        if folder.exists():
            try:
                latest = max((c.stat().st_mtime for c in folder.iterdir()), default=0.0)
                cnt = sum(1 for _ in folder.iterdir())
                mtimes.append((folder.name, latest + cnt * 1e-6))
            except OSError:
                pass
    return tuple(mtimes)


async def event_stream(cfg: ObservatoryConfig, mode: str = "live") -> AsyncGenerator[str, None]:
    last_sig = _snapshot_signature(cfg)
    ar0 = load_autoresearch_state(cfg.repo_root)
    last_evt_count = len(ar0.get("events", []))
    last_rt = await asyncio.to_thread(
        probe_runtime, cfg.repo_root, cfg.mlx_base_url,
        ar0["agent_heartbeats"], ar0["services"], is_demo=(mode == "demo")
    )
    last_rt_sig = (
        last_rt["active_agents_count"],
        last_rt["active_worker_processes"],
        last_rt["mlx"].get("reachable"),
        last_rt["mlx"].get("repo"),
        [(a["agent_id"], a["status"], a.get("current_exp_id")) for a in last_rt["agents"]],
    )

    yield f"event: connected\ndata: {json.dumps({'mode': mode, 'active_agents': last_rt['active_agents_count']})}\n\n"

    ticks = 0
    while True:
        await asyncio.sleep(1.5)
        ticks += 1
        if mode == "demo":
            if ticks % 10 == 0:
                yield ": keepalive\n\n"
            continue

        cur_sig = _snapshot_signature(cfg)
        ar = load_autoresearch_state(cfg.repo_root)
        cur_evt_count = len(ar.get("events", []))

        if cur_evt_count > last_evt_count:
            new_evts = ar["events"][last_evt_count:]
            last_evt_count = cur_evt_count
            yield f"event: event_appended\ndata: {json.dumps({'events': new_evts})}\n\n"

        if cur_sig != last_sig:
            last_sig = cur_sig
            yield f"event: state_changed\ndata: {json.dumps({'reason': 'artifact_updated'})}\n\n"

        rt = await asyncio.to_thread(
            probe_runtime, cfg.repo_root, cfg.mlx_base_url,
            ar["agent_heartbeats"], ar["services"], is_demo=False
        )
        rt_sig = (
            rt["active_agents_count"],
            rt["active_worker_processes"],
            rt["mlx"].get("reachable"),
            rt["mlx"].get("repo"),
            [(a["agent_id"], a["status"], a.get("current_exp_id")) for a in rt["agents"]],
        )
        if rt_sig != last_rt_sig:
            last_rt_sig = rt_sig
            yield f"event: runtime_update\ndata: {json.dumps(rt)}\n\n"
        elif ticks % 10 == 0:
            yield ": keepalive\n\n"
