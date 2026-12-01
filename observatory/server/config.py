"""Configuration and path-safety helpers for the TableSalt Research Observatory."""
from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path


def resolve_repo_root(explicit: Path | str | None = None) -> Path:
    """Resolve the read-only target TableSalt repository root.

    Preference order:
    1. Explicit argument (CLI / test override)
    2. TABLESALT_REPO_ROOT environment variable
    3. Main git worktree root via `git rev-parse --git-common-dir`
       (so running from a sibling git worktree observes the active main repo)
    4. Parent of `observatory/`
    """
    if explicit is not None:
        return Path(explicit).expanduser().resolve()
    env = os.environ.get("TABLESALT_REPO_ROOT")
    if env:
        return Path(env).expanduser().resolve()

    here = Path(__file__).resolve().parent
    try:
        out = subprocess.run(
            ["git", "-C", str(here), "rev-parse", "--git-common-dir"],
            capture_output=True,
            text=True,
            timeout=2.0,
            check=True,
        ).stdout.strip()
        if out:
            git_common = (here / out).resolve() if not Path(out).is_absolute() else Path(out).resolve()
            if git_common.name == ".git":
                return git_common.parent
    except Exception:
        pass
    return here.parent.parent


@dataclass(frozen=True)
class ObservatoryConfig:
    repo_root: Path
    observatory_root: Path
    demo_fixture_root: Path
    web_dist_dir: Path
    mlx_base_url: str = "http://127.0.0.1:8099"

    @classmethod
    def from_env(cls, repo_root: Path | str | None = None) -> "ObservatoryConfig":
        obs_root = Path(__file__).resolve().parent.parent
        return cls(
            repo_root=resolve_repo_root(repo_root),
            observatory_root=obs_root,
            demo_fixture_root=obs_root / "fixtures" / "demo_autoresearch",
            web_dist_dir=obs_root / "web" / "dist",
            mlx_base_url=os.environ.get("MLX_BASE_URL", "http://127.0.0.1:8099").rstrip("/"),
        )


def safe_resolve_under(base: Path, *parts: str) -> Path | None:
    """Strictly resolve `base / *parts` and reject any path traversal outside `base`."""
    try:
        base_resolved = base.resolve()
        candidate = base_resolved.joinpath(*parts).resolve()
        if candidate == base_resolved or candidate.is_relative_to(base_resolved):
            return candidate
    except Exception:
        return None
    return None
