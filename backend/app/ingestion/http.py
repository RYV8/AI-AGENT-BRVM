from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import httpx

from app.ingestion.types import FetchResult, SourceConfig


class IngestionHTTPClient:
    def __init__(self, timeout_seconds: int = 45) -> None:
        self.timeout_seconds = timeout_seconds
        self._last_fetch: dict[str, datetime] = {}

    async def _respect_min_delay(self, source: SourceConfig) -> None:
        if source.min_delay_seconds <= 0:
            return

        last = self._last_fetch.get(source.domain)
        if last is None:
            return

        elapsed = (datetime.now(tz=timezone.utc) - last).total_seconds()
        if elapsed < source.min_delay_seconds:
            await asyncio.sleep(source.min_delay_seconds - elapsed)

    async def fetch(self, url: str, source: SourceConfig, method: str = "GET") -> FetchResult:
        await self._respect_min_delay(source)

        attempts = max(1, source.max_retries + 1)
        last_error: str | None = None

        for attempt in range(1, attempts + 1):
            try:
                async with httpx.AsyncClient(timeout=self.timeout_seconds, verify=source.verify_ssl) as client:
                    response = await client.request(method=method, url=url)
            except httpx.HTTPError as exc:
                last_error = str(exc)
                if attempt < attempts:
                    await asyncio.sleep(source.backoff_factor ** (attempt - 1))
                    continue
                return FetchResult(
                    request_url=url,
                    status_code=None,
                    headers={},
                    body=b"",
                    error_message=last_error,
                )

            self._last_fetch[source.domain] = datetime.now(tz=timezone.utc)

            if response.status_code >= 500 and attempt < attempts:
                await asyncio.sleep(source.backoff_factor ** (attempt - 1))
                continue

            return FetchResult(
                request_url=url,
                status_code=response.status_code,
                headers={key.lower(): value for key, value in response.headers.items()},
                body=response.content,
                error_message=None if response.status_code < 500 else f"server_error_{response.status_code}",
            )

        return FetchResult(
            request_url=url,
            status_code=None,
            headers={},
            body=b"",
            error_message=last_error or "unknown_error",
        )
