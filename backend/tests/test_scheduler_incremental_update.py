from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from app.tasks import scheduler


def test_parse_json_output_accepts_logs_before_json() -> None:
    output = 'INFO sqlalchemy.engine.Engine select 1\n{"executed_steps": ["documents"]}'

    assert scheduler._parse_json_output(output) == {"executed_steps": ["documents"]}


@pytest.mark.asyncio
async def test_run_incremental_update_skips_optional_steps(monkeypatch) -> None:
    captured_command: list[str] = []

    class _Completed:
        stdout = json.dumps({"ok": True})
        stderr = ""

    def fake_run(command, check, capture_output, text):  # noqa: ANN001, ARG001
        captured_command.extend(command)
        return _Completed()

    async def immediate_thread(func):
        return func()

    monkeypatch.setattr(scheduler.subprocess, "run", fake_run)
    monkeypatch.setattr(scheduler.asyncio, "to_thread", immediate_thread)

    result = await scheduler._run_incremental_update(
        datetime(2026, 5, 23, tzinfo=timezone.utc),
        embedding_backend="native",
        include_prices=False,
        include_financials=False,
    )

    assert result == {"ok": True}
    assert captured_command[1].endswith("run_incremental_update.py")
    assert "--embedding-backend" in captured_command
    assert "native" in captured_command
    assert "--skip-prices" in captured_command
    assert "--skip-financials" in captured_command
