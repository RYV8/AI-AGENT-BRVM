from __future__ import annotations

from pathlib import Path


REPO_PREFIX = '/repo/'


def resolve_local_path(raw_path: str | Path | None, *, root: Path) -> Path | None:
    if raw_path is None:
        return None

    candidate = Path(str(raw_path))
    if candidate.exists():
        return candidate

    raw_value = str(candidate)
    if raw_value.startswith(REPO_PREFIX):
        repo_relative = raw_value.removeprefix(REPO_PREFIX)
        repo_candidate = root / repo_relative
        if repo_candidate.exists():
            return repo_candidate

    if not candidate.is_absolute():
        workspace_candidate = root / candidate
        if workspace_candidate.exists():
            return workspace_candidate

    return None
