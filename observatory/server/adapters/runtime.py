"""Real host/container/service process probing. Never fakes active agents."""
from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _parse_iso_age_s(ts_str: str | None) -> float | None:
    if not ts_str:
        return None
    try:
        s = ts_str.strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0.0, (datetime.now(timezone.utc) - dt).total_seconds())
    except Exception:
        return None


def probe_mlx_server(base_url: str) -> dict[str, Any]:
    try:
        with urllib.request.urlopen(f"{base_url}/health", timeout=0.45) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return {
            "reachable": True,
            "loaded": bool(data.get("loaded")),
            "repo": data.get("repo"),
            "load_seconds": data.get("load_seconds"),
            "prefetch": data.get("prefetch"),
        }
    except Exception:
        return {"reachable": False, "loaded": False, "repo": None, "load_seconds": None, "prefetch": None}


def probe_docker_containers() -> dict[str, Any]:
    try:
        proc = subprocess.run(
            ["docker", "ps", "--format", "{{json .}}"],
            capture_output=True,
            text=True,
            timeout=1.0,
        )
        if proc.returncode != 0:
            return {"available": False, "containers": [], "error": proc.stderr.strip()[:200]}
        containers: list[dict[str, Any]] = []
        for line in proc.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                c = json.loads(line)
            except json.JSONDecodeError:
                continue
            name = c.get("Names", "")
            img = c.get("Image", "")
            if "ts-variant" not in name and "tablesalt" not in name.lower() and "tablesalt" not in img.lower():
                continue
            state = (c.get("State") or "").lower()
            cmd = c.get("Command", "")
            active_exec: list[str] = []
            if state == "running":
                try:
                    top = subprocess.run(
                        ["docker", "top", name, "-o", "args"],
                        capture_output=True,
                        text=True,
                        timeout=0.7,
                    )
                    if top.returncode == 0:
                        for argline in top.stdout.splitlines()[1:]:
                            al = argline.strip()
                            if al and "sleep infinity" not in al:
                                active_exec.append(al[:160])
                except Exception:
                    pass
            containers.append({
                "name": name,
                "image": img,
                "state": state,
                "status": c.get("Status", ""),
                "command": cmd,
                "active_exec": active_exec,
                "is_actively_working": len(active_exec) > 0,
            })
        return {"available": True, "containers": containers, "error": None}
    except FileNotFoundError:
        return {"available": False, "containers": [], "error": "docker CLI not installed"}
    except Exception as exc:
        return {"available": False, "containers": [], "error": str(exc)[:200]}


def probe_host_processes() -> list[dict[str, Any]]:
    my_pid = os.getpid()
    patterns = ("opencode", "pipeline", "tatr_experiment", "ablate_", "score_all.py", "mlx_server.py")
    procs: list[dict[str, Any]] = []
    try:
        out = subprocess.run(
            ["ps", "-eo", "pid=,etime=,command="],
            capture_output=True,
            text=True,
            timeout=0.8,
        )
        if out.returncode != 0:
            return []
        for line in out.stdout.splitlines():
            parts = line.strip().split(None, 2)
            if len(parts) < 3:
                continue
            try:
                pid = int(parts[0])
            except ValueError:
                continue
            if pid == my_pid:
                continue
            etime, cmd = parts[1], parts[2]
            if "observatory" in cmd or "pytest" in cmd:
                continue
            if any(pat in cmd for pat in patterns):
                kind = "mlx_server" if "mlx_server.py" in cmd else "worker"
                procs.append({"pid": pid, "etime": etime, "command": cmd[:200], "kind": kind})
    except Exception:
        pass
    return procs


def reconcile_agents(
    heartbeats: list[dict[str, Any]],
    docker_info: dict[str, Any],
    host_procs: list[dict[str, Any]],
    configured_services: list[dict[str, Any]],
    *,
    is_demo: bool = False,
) -> list[dict[str, Any]]:
    """Produce honest agent list; never mark an agent Running from mere existence."""
    active_states = {"running", "hypothesizing", "patching", "inferring", "scoring", "proposing"}
    container_by_name = {c["name"]: c for c in docker_info.get("containers", [])}
    running_pids = {p["pid"] for p in host_procs}

    agents: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for hb in heartbeats:
        aid = str(hb.get("agent_id", "unknown"))
        seen_ids.add(aid)
        raw_state = str(hb.get("state", "waiting")).lower()
        age_s = _parse_iso_age_s(hb.get("heartbeat_ts"))
        cname = hb.get("container")
        cinfo = container_by_name.get(cname) if cname else None
        pid = hb.get("pid")
        has_live_proc = (isinstance(pid, int) and pid in running_pids) or bool(cinfo and cinfo.get("is_actively_working"))

        if is_demo:
            # Demo fixtures preserve their illustrative stage explicitly
            if raw_state in active_states:
                status = "running"
            elif raw_state in ("verified", "integrated"):
                status = "verified"
            elif raw_state in ("completed", "done"):
                status = "completed"
            elif raw_state in ("failed", "error"):
                status = "failed"
            else:
                status = "waiting"
            stale = False
        else:
            stale = (age_s is None or age_s > 60.0) and not has_live_proc
            if raw_state in ("verified", "integrated"):
                status = "verified"
            elif raw_state in ("completed", "done"):
                status = "completed"
            elif raw_state in ("failed", "error"):
                status = "failed"
            elif raw_state in active_states and not stale:
                status = "running"
            else:
                status = "waiting"

        elapsed_s = hb.get("elapsed_s")
        if elapsed_s is None and hb.get("started_at"):
            start_age = _parse_iso_age_s(hb.get("started_at"))
            if start_age is not None and not stale:
                elapsed_s = round(start_age, 1)

        agents.append({
            "agent_id": aid,
            "axis": hb.get("axis", "—"),
            "status": status,
            "raw_state": raw_state,
            "stale_heartbeat": stale,
            "heartbeat_age_s": round(age_s, 1) if age_s is not None else None,
            "current_exp_id": hb.get("current_exp_id"),
            "hypothesis": hb.get("hypothesis", ""),
            "runtime": f"{elapsed_s:.1f}s" if isinstance(elapsed_s, (int, float)) else (cinfo.get("status") if cinfo else "—"),
            "last_event": hb.get("last_event", ""),
            "scorer_calls_used": hb.get("scorer_calls_used", 0),
            "container": cname,
            "source": hb.get("_source", "shared/agents"),
            "signal_verified": not stale or status in ("completed", "verified", "failed") or is_demo,
        })

    # Surface running containers / host workers that lack a heartbeat file, honestly as containers/processes
    for c in docker_info.get("containers", []):
        if c["name"] in {a.get("container") for a in agents}:
            continue
        agents.append({
            "agent_id": c["name"],
            "axis": "unassigned (no heartbeat)",
            "status": "running" if c["is_actively_working"] else "waiting",
            "raw_state": "active_exec" if c["is_actively_working"] else c["command"],
            "stale_heartbeat": False,
            "heartbeat_age_s": None,
            "current_exp_id": None,
            "hypothesis": "No shared/agents/<id>.json telemetry emitted yet",
            "runtime": c["status"],
            "last_event": c["active_exec"][0] if c["active_exec"] else f"Container {c['state']} ({c['command']})",
            "scorer_calls_used": 0,
            "container": c["name"],
            "source": "docker ps / docker top",
            "signal_verified": True,
        })

    return agents


def probe_runtime(
    repo_root: Path,
    mlx_base_url: str,
    heartbeats: list[dict[str, Any]],
    configured_services: list[dict[str, Any]],
    *,
    is_demo: bool = False,
) -> dict[str, Any]:
    mlx = probe_mlx_server(mlx_base_url)
    docker_info = probe_docker_containers() if not is_demo else {"available": False, "containers": [], "error": "demo mode"}
    host_procs = probe_host_processes() if not is_demo else []
    agents = reconcile_agents(heartbeats, docker_info, host_procs, configured_services, is_demo=is_demo)
    running_agents = sum(1 for a in agents if a["status"] == "running")
    active_workers = [p for p in host_procs if p["kind"] == "worker"]
    return {
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "mlx": mlx,
        "docker": docker_info,
        "host_processes": host_procs,
        "active_worker_processes": len(active_workers),
        "agents": agents,
        "active_agents_count": running_agents,
    }
