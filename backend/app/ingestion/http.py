from __future__ import annotations

import asyncio
from collections.abc import Mapping
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.parse import urlsplit

import httpx

from app.ingestion.types import FetchResult, SourceConfig


DEFAULT_REQUEST_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'fr-FR,fr;q=0.9,en;q=0.8',
    'Cache-Control': 'no-cache',
    'Pragma': 'no-cache',
}


class IngestionHTTPClient:
    def __init__(self, timeout_seconds: int = 45) -> None:
        self.timeout_seconds = timeout_seconds
        self._last_fetch: dict[str, datetime] = {}
        self._clients: dict[bool, httpx.AsyncClient] = {}
        self._domain_locks: dict[str, asyncio.Lock] = {}

    def _get_client(self, source: SourceConfig) -> httpx.AsyncClient:
        client = self._clients.get(source.verify_ssl)
        if client is None:
            client = httpx.AsyncClient(
                timeout=self.timeout_seconds,
                verify=source.verify_ssl,
                follow_redirects=True,
            )
            self._clients[source.verify_ssl] = client
        return client

    def _get_domain_lock(self, domain: str) -> asyncio.Lock:
        lock = self._domain_locks.get(domain)
        if lock is None:
            lock = asyncio.Lock()
            self._domain_locks[domain] = lock
        return lock

    async def aclose(self) -> None:
        for client in self._clients.values():
            await client.aclose()
        self._clients.clear()
        self._domain_locks.clear()

    async def __aenter__(self) -> 'IngestionHTTPClient':
        return self

    async def __aexit__(self, exc_type, exc, tb) -> bool:  # noqa: ANN001
        await self.aclose()
        return False

    async def _respect_min_delay(self, source: SourceConfig) -> None:
        if source.min_delay_seconds <= 0:
            return

        last = self._last_fetch.get(source.domain)
        if last is None:
            return

        elapsed = (datetime.now(tz=timezone.utc) - last).total_seconds()
        if elapsed < source.min_delay_seconds:
            await asyncio.sleep(source.min_delay_seconds - elapsed)

    def _build_headers(
        self,
        url: str,
        extra_headers: Mapping[str, str] | None = None,
        *,
        data: Mapping[str, object] | bytes | str | None = None,
    ) -> dict[str, str]:
        parts = urlsplit(url)
        referer = f'{parts.scheme}://{parts.netloc}/' if parts.scheme and parts.netloc else url
        default_content_headers = {'Content-Type': 'application/x-www-form-urlencoded'} if isinstance(data, Mapping) else {}
        return {
            **DEFAULT_REQUEST_HEADERS,
            'Referer': referer,
            **default_content_headers,
            **(dict(extra_headers) if extra_headers else {}),
        }

    def _encode_request_body(self, data: Mapping[str, object] | bytes | str | None) -> bytes:
        if data is None:
            return b''
        if isinstance(data, bytes):
            return data
        if isinstance(data, str):
            return data.encode('utf-8')
        if isinstance(data, Mapping):
            items = [(str(key), '' if value is None else str(value)) for key, value in data.items()]
            return urlencode(items).encode('utf-8')
        raise TypeError(f'Unsupported request payload type: {type(data)!r}')

    async def fetch(
        self,
        url: str,
        source: SourceConfig,
        method: str = 'GET',
        *,
        data: Mapping[str, object] | bytes | str | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> FetchResult:
        attempts = max(1, source.max_retries + 1)
        last_error: str | None = None
        request_method = method.upper()
        request_body = self._encode_request_body(data)
        lock = self._get_domain_lock(source.domain)

        for attempt in range(1, attempts + 1):
            async with lock:
                await self._respect_min_delay(source)
                self._last_fetch[source.domain] = datetime.now(tz=timezone.utc)

            try:
                client = self._get_client(source)
                response = await client.request(
                    method=request_method,
                    url=url,
                    headers=self._build_headers(url, headers, data=data),
                    content=request_body or None,
                )
            except httpx.HTTPError as exc:
                last_error = str(exc)
                if attempt < attempts:
                    await asyncio.sleep(source.backoff_factor ** (attempt - 1))
                    continue
                return FetchResult(
                    request_url=url,
                    status_code=None,
                    headers={},
                    body=b'',
                    error_message=last_error,
                    request_method=request_method,
                    request_body=request_body,
                )

            if response.status_code >= 500 and attempt < attempts:
                await asyncio.sleep(source.backoff_factor ** (attempt - 1))
                continue

            return FetchResult(
                request_url=url,
                status_code=response.status_code,
                headers={key.lower(): value for key, value in response.headers.items()},
                body=response.content,
                error_message=None if response.status_code < 500 else f'server_error_{response.status_code}',
                request_method=request_method,
                request_body=request_body,
                response_url=str(response.url),
            )

        return FetchResult(
            request_url=url,
            status_code=None,
            headers={},
            body=b'',
            error_message=last_error or 'unknown_error',
            request_method=request_method,
            request_body=request_body,
        )
