"""Read-only adapter for challenge/autoresearch/, Data Contract files, and optional .coral/public/."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from .repo import parse_adr_blocks


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for idx, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                obj.setdefault("_line", idx)
                rows.append(obj)
        except json.JSONDecodeError:
            continue
    return rows


def _iso_mtime(path: Path) -> str:
    return datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat()


def load_autoresearch_state(repo_root: Path, *, shared_override: Path | None = None) -> dict[str, Any]:
    ar_root = repo_root / "challenge" / "autoresearch"
    shared_root = shared_override if shared_override is not None else (ar_root / "shared")

    # 1. Compose services (configured container slots, NOT active status)
    services: list[dict[str, Any]] = []
    compose_path = ar_root / "compose.yaml"
    if compose_path.exists():
        try:
            comp = yaml.safe_load(compose_path.read_text(encoding="utf-8")) or {}
            for name, cfg in (comp.get("services") or {}).items():
                services.append({
                    "service": name,
                    "container_name": cfg.get("container_name", name),
                    "image": cfg.get("image", ""),
                    "mem_limit": cfg.get("mem_limit", ""),
                    "cpus": cfg.get("cpus", ""),
                    "command": cfg.get("command", []),
                })
        except Exception:
            pass

    # 2. Smoke logs in challenge/autoresearch/runs/*.txt
    run_logs: list[dict[str, Any]] = []
    runs_dir = ar_root / "runs"
    if runs_dir.exists():
        for p in sorted(runs_dir.glob("*.txt")):
            txt = p.read_text(encoding="utf-8", errors="replace")
            final_m = re.search(r"(?:FINAL|final)[^\d]*(\d+\.\d+)", txt)
            sec_m = re.search(r"baseline_s=(\d+\.\d+)", txt)
            run_logs.append({
                "id": p.stem,
                "filename": p.name,
                "path": str(p.relative_to(repo_root)) if p.is_relative_to(repo_root) else str(p),
                "ts": _iso_mtime(p),
                "final": float(final_m.group(1)) if final_m else None,
                "seconds": float(sec_m.group(1)) if sec_m else None,
                "preview": "\n".join(txt.splitlines()[:12]),
                "line_count": len(txt.splitlines()),
            })

    # 3. Workspaces (a, b, c)
    workspaces: list[dict[str, Any]] = []
    ws_root = ar_root / "workspaces"
    if ws_root.exists():
        for ws in sorted(ws_root.iterdir()):
            if not ws.is_dir():
                continue
            rk_path = ws / "ranking.json"
            rk = _read_json(rk_path) if rk_path.exists() else None
            pred_count = len(list((ws / "pred").glob("table_*.html"))) if (ws / "pred").exists() else 0
            workspaces.append({
                "workspace": ws.name,
                "pred_count": pred_count,
                "ranking": rk[0] if isinstance(rk, list) and rk else rk,
                "ts": _iso_mtime(rk_path) if rk_path.exists() else _iso_mtime(ws),
            })

    # 4. Data Contract files in shared/
    agents_dir = shared_root / "agents"
    agent_heartbeats: list[dict[str, Any]] = []
    if agents_dir.exists():
        for p in sorted(agents_dir.glob("*.json")):
            obj = _read_json(p)
            if isinstance(obj, dict):
                obj.setdefault("agent_id", p.stem)
                obj["_source"] = str(p)
                agent_heartbeats.append(obj)

    experiments = _read_jsonl(shared_root / "experiments.jsonl")
    events = _read_jsonl(shared_root / "events.jsonl")

    proposals: list[dict[str, Any]] = []
    prop_dir = shared_root / "proposals"
    if prop_dir.exists():
        for p in sorted(prop_dir.glob("*.json")):
            obj = _read_json(p)
            if isinstance(obj, dict):
                obj.setdefault("proposal_id", p.stem)
                obj["_source"] = str(p)
                proposals.append(obj)

    shared_adrs: list[dict[str, Any]] = []
    adr_dir = shared_root / "adr"
    if adr_dir.exists():
        for p in sorted(adr_dir.glob("*.md")):
            txt = p.read_text(encoding="utf-8", errors="replace")
            rel = str(p.relative_to(repo_root)) if p.is_relative_to(repo_root) else str(p)
            parsed = parse_adr_blocks(txt, rel)
            if parsed:
                shared_adrs.extend(parsed)
            else:
                shared_adrs.append({
                    "id": p.stem,
                    "title": txt.splitlines()[0].lstrip("# ").strip() if txt.splitlines() else p.stem,
                    "date": _iso_mtime(p)[:10],
                    "status": "proposed",
                    "context": txt[:400],
                    "options": "",
                    "choice": "",
                    "evidence": "",
                    "revisit": "",
                    "exp_refs": sorted(set(re.findall(r"\bexp-\d+\b", txt, re.I))),
                    "error_refs": [],
                    "source": rel,
                })

    baseline_files: list[str] = []
    base_dir = shared_root / "baseline"
    if base_dir.exists():
        baseline_files = [
            p.name for p in sorted(base_dir.iterdir())
            if p.name != ".gitkeep"
        ]

    # 5. Optional .coral/public/ compatibility
    coral_public = repo_root / ".coral" / "public"
    coral_present = coral_public.exists() and coral_public.is_dir()
    coral_notes: list[dict[str, Any]] = []
    coral_attempts: list[dict[str, Any]] = []
    if coral_present:
        notes_dir = coral_public / "notes"
        if notes_dir.exists():
            for p in sorted(notes_dir.glob("*")):
                if p.is_file():
                    coral_notes.append({"name": p.name, "ts": _iso_mtime(p), "text": p.read_text(errors="replace")[:1000]})
        attempts_dir = coral_public / "attempts"
        if attempts_dir.exists():
            for p in sorted(attempts_dir.glob("*.json")):
                obj = _read_json(p)
                if isinstance(obj, dict):
                    coral_attempts.append(obj)

    contract_status = [
        {"name": "shared/agents/*.json", "present": len(agent_heartbeats) > 0, "count": len(agent_heartbeats), "purpose": "Live agent heartbeat, axis, hypothesis, pid"},
        {"name": "shared/experiments.jsonl", "present": (shared_root / "experiments.jsonl").exists(), "count": len(experiments), "purpose": "Immutable experiment lineage & scorer-call budget"},
        {"name": "shared/events.jsonl", "present": (shared_root / "events.jsonl").exists(), "count": len(events), "purpose": "Real-time structured agent research event stream"},
        {"name": "shared/proposals/*.json", "present": len(proposals) > 0, "count": len(proposals), "purpose": "Statistical promotion gate proposals & CI/sign-test verdicts"},
        {"name": "shared/adr/*.md", "present": len(shared_adrs) > 0, "count": len(shared_adrs), "purpose": "Architecture Decision Records linked to experiments"},
        {"name": ".coral/public/", "present": coral_present, "count": len(coral_attempts) + len(coral_notes), "purpose": "Optional CORAL shared notes & attempt ledger"},
    ]

    return {
        "services": services,
        "run_logs": run_logs,
        "workspaces": workspaces,
        "agent_heartbeats": agent_heartbeats,
        "experiments": experiments,
        "events": events,
        "proposals": proposals,
        "shared_adrs": shared_adrs,
        "baseline_files": baseline_files,
        "coral": {"present": coral_present, "notes": coral_notes, "attempts": coral_attempts},
        "contract_status": contract_status,
    }
