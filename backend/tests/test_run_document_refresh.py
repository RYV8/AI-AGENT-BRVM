from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / 'scripts' / 'run_document_refresh.py'
SPEC = importlib.util.spec_from_file_location('run_document_refresh', MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
run_document_refresh = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run_document_refresh)


def _args() -> object:
    return type(
        'Args',
        (),
        {
            'symbols': '',
            'updated_after': '',
            'lookback_minutes': 60,
            'text_mode': 'auto',
            'embedding_backend': 'hash',
        },
    )()


def test_run_document_refresh_uses_changed_document_ids(monkeypatch) -> None:
    captured_commands: list[list[str]] = []

    def fake_run_command(command):
        captured_commands.append(command)
        if command[1].endswith('materialize_source_documents.py'):
            return {'changed_document_ids': ['doc-1', 'doc-2']}
        if command[1].endswith('index_source_documents.py'):
            assert '--document-ids-file' in command
            document_ids_file = Path(command[command.index('--document-ids-file') + 1])
            assert json.loads(document_ids_file.read_text(encoding='utf-8')) == ['doc-1', 'doc-2']
            return {'documents_seen': 2, 'indexed': 2, 'skipped_existing': 0, 'skipped_empty': 0, 'failed': [], 'preview': []}
        raise AssertionError(command)

    monkeypatch.setattr(run_document_refresh, '_run_command', fake_run_command)
    monkeypatch.setattr(run_document_refresh, '_parse_cutoff', lambda raw_value, lookback_minutes: run_document_refresh.datetime.now(run_document_refresh.timezone.utc))
    monkeypatch.setattr(run_document_refresh, 'parse_args', _args)

    summary = run_document_refresh.main()

    assert summary['materialize']['changed_document_ids'] == ['doc-1', 'doc-2']
    assert summary['index']['indexed'] == 2
    assert any('--document-ids-file' in command for command in captured_commands)


def test_run_document_refresh_skips_index_when_no_changes(monkeypatch) -> None:
    captured_commands: list[list[str]] = []

    def fake_run_command(command):
        captured_commands.append(command)
        return {'changed_document_ids': []}

    monkeypatch.setattr(run_document_refresh, '_run_command', fake_run_command)
    monkeypatch.setattr(run_document_refresh, '_parse_cutoff', lambda raw_value, lookback_minutes: run_document_refresh.datetime.now(run_document_refresh.timezone.utc))
    monkeypatch.setattr(run_document_refresh, 'parse_args', _args)

    summary = run_document_refresh.main()

    assert summary['index']['stderr'] == 'no_changed_documents_to_index'
    assert len(captured_commands) == 1


def test_parse_json_output_accepts_sql_logs_before_summary() -> None:
    output = """
2026-05-23 16:51:36,209 INFO sqlalchemy.engine.Engine select pg_catalog.version()
2026-05-23 16:51:39,048 INFO sqlalchemy.engine.Engine [generated] ()
{
  "documents_seen": 1,
  "changed_document_ids": ["doc-1"],
  "failed": []
}
"""

    parsed = run_document_refresh._parse_json_output(output)

    assert parsed == {'documents_seen': 1, 'changed_document_ids': ['doc-1'], 'failed': []}


def test_run_command_returns_structured_failure(monkeypatch) -> None:
    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(args=args[0], returncode=1, stdout='', stderr='boom')

    monkeypatch.setattr(run_document_refresh.subprocess, 'run', fake_run)

    summary = run_document_refresh._run_command(['python', 'broken.py'])

    assert summary['ok'] is False
    assert summary['returncode'] == 1
    assert summary['stderr'] == 'boom'
