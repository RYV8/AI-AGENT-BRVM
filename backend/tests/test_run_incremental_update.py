from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / 'scripts' / 'run_incremental_update.py'
SPEC = importlib.util.spec_from_file_location('run_incremental_update', MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
run_incremental_update = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run_incremental_update)


def _args() -> object:
    return type(
        'Args',
        (),
        {
            'symbols': 'NSBC,SIBC',
            'updated_after': '',
            'lookback_minutes': 60,
            'text_mode': 'auto',
            'embedding_backend': 'native',
            'as_of_date': '2026-05-23',
            'skip_documents': False,
            'skip_prices': True,
            'skip_financials': True,
            'skip_analytics': False,
            'analytics_dry_run': True,
        },
    )()


def test_run_incremental_update_orchestrates_selected_steps(monkeypatch) -> None:
    captured_commands: list[list[str]] = []

    def fake_run_command(command):
        captured_commands.append(command)
        return {'ok': True, 'script': Path(command[1]).name}

    monkeypatch.setattr(run_incremental_update, '_run_command', fake_run_command)
    monkeypatch.setattr(run_incremental_update, 'parse_args', _args)
    monkeypatch.setattr(
        run_incremental_update,
        '_parse_cutoff',
        lambda raw_value, lookback_minutes: run_incremental_update.datetime(2026, 5, 23, tzinfo=run_incremental_update.timezone.utc),
    )

    summary = run_incremental_update.main()

    assert summary['symbols'] == ['NSBC', 'SIBC']
    assert summary['executed_steps'] == ['documents', 'analytics']
    assert summary['skipped_steps'] == ['prices', 'financials']
    assert captured_commands[0][1].endswith('run_document_refresh.py')
    assert '--embedding-backend' in captured_commands[0]
    assert 'native' in captured_commands[0]
    assert captured_commands[1][1].endswith('build_company_analytics.py')
    assert '--dry-run' in captured_commands[1]


def test_parse_json_output_accepts_noisy_subprocess_output() -> None:
    output = 'INFO sqlalchemy.engine.Engine select 1\n{"ok": true, "rows": 2}'

    assert run_incremental_update._parse_json_output(output) == {'ok': True, 'rows': 2}


def test_run_command_returns_structured_failure(monkeypatch) -> None:
    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(args=args[0], returncode=1, stdout='', stderr='boom')

    monkeypatch.setattr(run_incremental_update.subprocess, 'run', fake_run)

    summary = run_incremental_update._run_command(['python', 'broken.py'])

    assert summary['ok'] is False
    assert summary['returncode'] == 1
    assert summary['stderr'] == 'boom'
