"""FastAPI read-only application for the TableSalt Research Observatory."""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import service
from .config import ObservatoryConfig, safe_resolve_under
from .stream import event_stream


def create_app(repo_root: Path | str | None = None) -> FastAPI:
    cfg = ObservatoryConfig.from_env(repo_root)
    app = FastAPI(title="TableSalt Research Observatory", version="0.1.0")
    app.state.cfg = cfg

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:8420", "http://localhost:8420"],
        allow_methods=["GET"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def api_health(mode: str = Query("live")) -> dict[str, Any]:
        st = service.get_full_state(cfg, mode)
        return {
            "ok": True,
            "mode": st["mode"],
            "is_demo": st["is_demo"],
            "repo_root": st["repo_root"],
            "active_agents": st["runtime"]["active_agents_count"],
            "mlx_reachable": st["runtime"]["mlx"]["reachable"],
            "experiments_count": len(st["experiments"]),
        }

    @app.get("/api/overview")
    def api_overview(mode: str = Query("live")) -> dict[str, Any]:
        return service.get_overview(cfg, mode)

    @app.get("/api/experiments")
    def api_experiments(mode: str = Query("live")) -> dict[str, Any]:
        st = service.get_full_state(cfg, mode)
        exps = st["experiments"]
        edges = []
        ids = {e["exp_id"] for e in exps}
        for e in exps:
            if e.get("parent_exp_id") and e["parent_exp_id"] in ids:
                edges.append({"source": e["parent_exp_id"], "target": e["exp_id"], "kind": "lineage"})
            elif e.get("baseline_exp_id") and e["baseline_exp_id"] in ids:
                edges.append({"source": e["baseline_exp_id"], "target": e["exp_id"], "kind": "baseline"})
        return {
            "mode": st["mode"],
            "is_demo": st["is_demo"],
            "experiments": exps,
            "edges": edges,
            "agents": st["runtime"]["agents"],
            "proposals": st["proposals"],
        }

    @app.get("/api/experiments/{exp_id}")
    def api_experiment_detail(exp_id: str, mode: str = Query("live")) -> dict[str, Any]:
        st = service.get_full_state(cfg, mode)
        exp = next((e for e in st["experiments"] if e["exp_id"] == exp_id), None)
        if exp is None:
            raise HTTPException(status_code=404, detail=f"Experiment {exp_id} not found")
        adr = next((a for a in st["decisions_doc"]["adrs"] if a["id"] == exp.get("adr_id")), None)
        proposal = next((p for p in st["proposals"] if p.get("exp_id") == exp_id), None)
        tables = st["tables_by_run"].get(exp_id, [])
        return {
            "mode": st["mode"],
            "is_demo": st["is_demo"],
            "experiment": exp,
            "adr": adr,
            "proposal": proposal,
            "tables": tables,
        }

    @app.get("/api/benchmarks/summary")
    def api_benchmarks_summary(mode: str = Query("live")) -> dict[str, Any]:
        return service.get_benchmarks_summary(cfg, mode)

    @app.get("/api/benchmarks/compare")
    def api_benchmarks_compare(
        dataset: str = Query("dev"),
        baseline: str = Query(...),
        candidate: str = Query(...),
        mode: str = Query("live"),
    ) -> dict[str, Any]:
        try:
            return service.get_benchmark_compare(cfg, mode=mode, dataset=dataset, baseline=baseline, candidate=candidate)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @app.get("/api/errors/list")
    def api_errors_list(
        dataset: str = Query("dev"),
        candidate: str | None = Query(None),
        baseline: str | None = Query(None),
        tier: str | None = Query(None),
        style: str | None = Query(None),
        error_class: str | None = Query(None),
        agent: str | None = Query(None),
        experiment: str | None = Query(None),
        regressions_only: bool = Query(False),
        mode: str = Query("live"),
    ) -> dict[str, Any]:
        # If agent or experiment is passed, resolve candidate prediction dir from experiment
        eff_candidate = candidate or experiment
        if agent and not eff_candidate:
            st = service.get_full_state(cfg, mode)
            match = next((e for e in st["experiments"] if e.get("agent_id") == agent and e.get("pred_dir")), None)
            if match:
                eff_candidate = match["exp_id"] if st["is_demo"] else Path(match["pred_dir"]).name
        return service.get_error_list(
            cfg,
            mode=mode,
            dataset=dataset,
            candidate=eff_candidate,
            baseline=baseline,
            tier=tier or None,
            style=style or None,
            error_class=error_class or None,
            regressions_only=regressions_only,
        )

    @app.get("/api/errors/inspect")
    def api_errors_inspect(
        dataset: str = Query("dev"),
        tid: str = Query("table_016"),
        candidate: str | None = Query(None),
        baseline: str | None = Query(None),
        mode: str = Query("live"),
    ) -> dict[str, Any]:
        try:
            return service.get_error_inspect(cfg, mode=mode, dataset=dataset, tid=tid, candidate=candidate, baseline=baseline)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc))

    @app.get("/api/images/{dataset}/{tid}")
    def api_image(dataset: str, tid: str) -> FileResponse:
        if ".." in dataset or ".." in tid or "/" in dataset or "/" in tid:
            raise HTTPException(status_code=400, detail="Invalid image path segment")
        data_root = cfg.repo_root / "data"
        tdir = safe_resolve_under(data_root, dataset, tid)
        if tdir is None or not tdir.exists():
            raise HTTPException(status_code=404, detail="Table directory not found")
        for ext, media in (("image.png", "image/png"), ("image.jpg", "image/jpeg")):
            img = safe_resolve_under(tdir, ext)
            if img is not None and img.exists() and img.is_file():
                return FileResponse(img, media_type=media)
        raise HTTPException(status_code=404, detail="Image not found")

    @app.get("/api/feed")
    def api_feed(
        mode: str = Query("live"),
        event_type: str | None = Query(None),
        agent_id: str | None = Query(None),
    ) -> dict[str, Any]:
        st = service.get_full_state(cfg, mode)
        events = st["feed"]
        if event_type:
            events = [e for e in events if e.get("type") == event_type]
        if agent_id:
            events = [e for e in events if e.get("agent_id") == agent_id]
        return {"mode": st["mode"], "is_demo": st["is_demo"], "events": events}

    @app.get("/api/knowledge")
    def api_knowledge(mode: str = Query("live")) -> dict[str, Any]:
        st = service.get_full_state(cfg, mode)
        return {"mode": st["mode"], "is_demo": st["is_demo"], **st["knowledge"]}

    @app.get("/api/governance")
    def api_governance(mode: str = Query("live")) -> dict[str, Any]:
        st = service.get_full_state(cfg, mode)
        exps = st["experiments"]
        stages = ["proposed", "locally_measured", "statistically_verified", "lead_approved", "integrated"]
        ladder = {s: [e for e in exps if e.get("governance_stage") == s] for s in stages}
        return {
            "mode": st["mode"],
            "is_demo": st["is_demo"],
            "stages": stages,
            "ladder": ladder,
            "proposals": st["proposals"],
            "adrs": st["decisions_doc"]["adrs"],
            "open_decisions": st["decisions_doc"]["open_decisions"],
            "upstream_doc": st["upstream_doc"],
            "contract_status": st["autoresearch"]["contract_status"],
            "read_only": True,
            "write_endpoints_enabled": False,
        }

    @app.get("/api/stream")
    async def api_stream(mode: str = Query("live")) -> StreamingResponse:
        return StreamingResponse(
            event_stream(cfg, mode=("demo" if mode == "demo" else "live")),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
        )

    # Serve built frontend SPA when present
    dist = cfg.web_dist_dir
    if dist.exists() and (dist / "index.html").exists():
        assets_dir = dist / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        @app.get("/{full_path:path}")
        def spa_fallback(full_path: str):
            if full_path.startswith("api/"):
                raise HTTPException(status_code=404, detail="API endpoint not found")
            candidate = safe_resolve_under(dist, full_path) if full_path else None
            if candidate is not None and candidate.is_file():
                return FileResponse(candidate)
            return HTMLResponse((dist / "index.html").read_text(encoding="utf-8"))

    return app


app = create_app()


def main() -> None:
    import uvicorn

    ap = argparse.ArgumentParser(description="TableSalt Research Observatory server")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8420)
    ap.add_argument("--repo-root", default=None)
    args = ap.parse_args()
    application = create_app(args.repo_root) if args.repo_root else app
    uvicorn.run(application, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
