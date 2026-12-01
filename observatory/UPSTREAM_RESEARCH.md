# TableSalt Research Observatory — Upstream Research & Prior Art

Problem: Provide a local, read-only, real-time web observatory for parallel agentic OCR research (live agents, lineage, benchmarks with CIs/provenance, 3-pane table cell/span diff explorer, knowledge graph, and promotion governance) without adding heavy infrastructure or modifying Claude's orchestration.

Searched:
- Internal repo: `gallery.py`, `pipeline/board.py`, `pipeline/store.py`, `scripts/mlx_server.py`, `challenge/autoresearch/`
- External: CORAL (`Human-Agent-Society/CORAL`), Langfuse, Arize Phoenix, Pydantic Logfire / OpenLLMetry, Inspect AI View, MLflow UI, Aimstack

## Candidate Evaluation

| Candidate | Architecture | Strengths | Why Adopted / Adapted / Rejected | Decision |
|---|---|---|---|---|
| **CORAL UI** (`Human-Agent-Society/CORAL`) | React SPA + async Python Starlette + SSE reading `.coral/public/` & git worktrees | Designed explicitly for multi-agent autoresearch (score progression, attempt inspector, agent health, zero heavy DB) | Architecture pattern is an exact fit; CORAL itself is not installed in repo and lacks TableSalt's 3-pane HTML table/QA/span visual error explorer and 5-stage governance gate | **ADAPT architecture + read `.coral/public/` if present** |
| **Langfuse** (self-hosted) | Next.js + Postgres + ClickHouse + Redis + MinIO (multi-container Docker) | Rich LLM trace/prompt UI | Violates §9 constraints: heavy cloud-style multi-DB Docker stack for a local read-only file/SQLite workspace; no HTML table structure/span diff | **REJECT** |
| **LangSmith / Pydantic Logfire** | Cloud SaaS / hosted collector | Zero local DB setup | Violates §9 local-first / no-cloud-dependency / no-third-party-telemetry rules | **REJECT** |
| **Arize Phoenix** | Local Python + OTel (`px.launch_app()`) | Agent trajectory & span tree viewer, zero Docker | Requires runtime instrumentation hooks inside agents (violates read-only observation of existing logs/artifacts) and cannot render table cell/span diffs or ADR governance | **REJECT** |
| **Inspect AI View / MLflow / Aimstack** | Static/FastAPI log viewers | Sample pass/fail inspection (`inspect view`), metric comparison (`Aim`) | Generic scalar/chat viewers; cannot parse `evaluate.py` TEDS/QA/cell diffs, `DECISIONS.md` ADRs, or `ERRORS.md` knowledge graph | **REJECT** |
| **Internal: `gallery.py` + `pipeline/board.py`** | Pure Python stdlib HTML builders + `evaluate.py`/`eval_qa.py` | Proven 3-column table view, footprint diff styling, official TEDS/QA arithmetic decomposition | Static one-shot HTML; `gallery.py` `_TableParser` has a `rowspan` `occupied`-grid bug | **REUSE scoring (`evaluate.py`, `eval_qa.py`) & 3-pane diff concept; fix `occupied` grid bug** |

## Resulting Minimal Architecture
- **Backend:** Lightweight Python **FastAPI + SSE** read-only adapter layer (`observatory/server/`) using `sqlite3` `?mode=ro`, direct imports of `evaluate.py` / `eval_qa.py` from `repo_root`, and `asyncio` file-mtime + process/Docker/MLX polling over `/api/stream`. Zero new database, zero Docker/Kafka/Postgres.
- **Frontend:** **Vite + React + TypeScript + Tailwind CSS + Recharts + `@xyflow/react`** (`observatory/web/`), dark-mode scientific control center built into static assets served directly by FastAPI (or Vite dev server in dev).
- **Live vs. Demo Boundary:** Default `mode=live` reads strictly from `repo_root` and reports real process/heartbeat state (`0` active agents when idle). Explicit `mode=demo` loads isolated 3-parallel-agent fixtures under `observatory/fixtures/demo_autoresearch/` with an unmistakable UI banner.
