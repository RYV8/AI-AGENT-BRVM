from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / 'backend' / 'app' / 'ingestion' / 'local_paths.py'
SPEC = importlib.util.spec_from_file_location('local_paths', MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
local_paths = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(local_paths)


def test_resolve_local_path_handles_repo_prefixed_paths(tmp_path: Path) -> None:
    workspace_root = tmp_path / 'workspace'
    target = workspace_root / 'storage' / 'raw' / 'normalized' / 'source_documents' / 'sample.pdf'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b'%PDF-1.4')

    resolved = local_paths.resolve_local_path('/repo/storage/raw/normalized/source_documents/sample.pdf', root=workspace_root)

    assert resolved == target


def test_resolve_local_path_keeps_direct_workspace_paths(tmp_path: Path) -> None:
    workspace_root = tmp_path / 'workspace'
    target = workspace_root / 'data' / 'report.txt'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('hello', encoding='utf-8')

    resolved = local_paths.resolve_local_path(target, root=workspace_root)

    assert resolved == target
