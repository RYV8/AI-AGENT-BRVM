from __future__ import annotations

import asyncio
import app.ingestion.http as ingestion_http
from dataclasses import replace
from app.ingestion.http import IngestionHTTPClient
from app.ingestion.source_registry import get_source


class _FakeResponse:
    def __init__(self) -> None:
        self.status_code = 200
        self.headers = {'content-type': 'text/html; charset=UTF-8'}
        self.content = b'<html></html>'
        self.url = 'https://www.africabourse.com/getresource'


class _FakeAsyncClient:
    calls: list[dict[str, object]] = []
    instances = 0
    closed = 0

    def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
        type(self).instances += 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb) -> bool:  # noqa: ANN001
        return False

    async def aclose(self) -> None:
        type(self).closed += 1

    async def request(self, method: str, url: str, headers=None, content=None):  # noqa: ANN001
        self.calls.append(
            {
                'method': method,
                'url': url,
                'headers': dict(headers or {}),
                'content': content,
            }
        )
        return _FakeResponse()


async def test_ingestion_http_client_sets_form_content_type_for_mapping_payload(monkeypatch) -> None:
    _FakeAsyncClient.calls.clear()
    monkeypatch.setattr(ingestion_http.httpx, 'AsyncClient', _FakeAsyncClient)

    client = IngestionHTTPClient(timeout_seconds=5)
    source = get_source('africabourse.com')

    result = await client.fetch(
        url='https://www.africabourse.com/getresource',
        source=source,
        method='POST',
        data={'pubid': '1', 'locale': 'fr'},
        headers={'X-Requested-With': 'XMLHttpRequest'},
    )

    assert result.ok is True
    assert result.request_method == 'POST'
    assert result.request_body == b'pubid=1&locale=fr'
    assert len(_FakeAsyncClient.calls) == 1
    request = _FakeAsyncClient.calls[0]
    assert request['content'] == b'pubid=1&locale=fr'
    assert request['headers']['Content-Type'] == 'application/x-www-form-urlencoded'
    assert request['headers']['X-Requested-With'] == 'XMLHttpRequest'

async def test_ingestion_http_client_reuses_async_client_for_same_source_settings(monkeypatch) -> None:
    _FakeAsyncClient.calls.clear()
    _FakeAsyncClient.instances = 0
    _FakeAsyncClient.closed = 0
    monkeypatch.setattr(ingestion_http.httpx, 'AsyncClient', _FakeAsyncClient)

    client = IngestionHTTPClient(timeout_seconds=5)
    source = get_source('richbourse.com')

    await client.fetch(url='https://www.richbourse.com/a', source=source)
    await client.fetch(url='https://www.richbourse.com/b', source=source)
    await client.aclose()

    assert _FakeAsyncClient.instances == 1
    assert _FakeAsyncClient.closed == 1
    assert [call['url'] for call in _FakeAsyncClient.calls] == [
        'https://www.richbourse.com/a',
        'https://www.richbourse.com/b',
    ]


async def test_ingestion_http_client_allows_inflight_same_domain_requests_after_min_delay(monkeypatch) -> None:
    first_started = asyncio.Event()
    second_started = asyncio.Event()
    release_first = asyncio.Event()
    sleep_calls: list[float] = []
    request_calls: list[str] = []
    real_sleep = asyncio.sleep

    class _BlockingAsyncClient:
        def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
            pass

        async def aclose(self) -> None:
            return None

        async def request(self, method: str, url: str, headers=None, content=None):  # noqa: ANN001
            request_calls.append(url)
            if len(request_calls) == 1:
                first_started.set()
                await release_first.wait()
            else:
                second_started.set()
            return _FakeResponse()

    async def _fake_sleep(delay: float) -> None:
        sleep_calls.append(delay)
        await real_sleep(0)

    monkeypatch.setattr(ingestion_http.httpx, 'AsyncClient', _BlockingAsyncClient)
    monkeypatch.setattr(ingestion_http.asyncio, 'sleep', _fake_sleep)

    client = IngestionHTTPClient(timeout_seconds=5)
    source = replace(get_source('richbourse.com'), min_delay_seconds=0.01, max_retries=0, backoff_factor=1.0)

    task_one = asyncio.create_task(client.fetch(url='https://www.richbourse.com/a', source=source))
    await asyncio.wait_for(first_started.wait(), timeout=1)

    task_two = asyncio.create_task(client.fetch(url='https://www.richbourse.com/b', source=source))
    await asyncio.wait_for(second_started.wait(), timeout=1)

    assert len(request_calls) == 2
    assert len(sleep_calls) == 1
    assert 0 < sleep_calls[0] <= source.min_delay_seconds

    release_first.set()
    result_one, result_two = await asyncio.gather(task_one, task_two)

    assert result_one.ok is True
    assert result_two.ok is True
    assert request_calls == [
        'https://www.richbourse.com/a',
        'https://www.richbourse.com/b',
    ]

