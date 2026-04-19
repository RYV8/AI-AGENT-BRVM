from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.ingestion.types import FetchResult, SourceConfig


class RawPayloadStore:
    def __init__(self, root_path: str | Path) -> None:
        self.root_path = Path(root_path)
        self.cache_path = self.root_path / "cache"
        self.payload_path = self.root_path / "payloads"
        self.cache_path.mkdir(parents=True, exist_ok=True)
        self.payload_path.mkdir(parents=True, exist_ok=True)

    def _url_cache_file(self, request_url: str) -> Path:
        key = hashlib.sha1(request_url.encode("utf-8")).hexdigest()
        return self.cache_path / f"{key}.json"

    def lookup(self, request_url: str) -> dict[str, Any] | None:
        cache_file = self._url_cache_file(request_url)
        if not cache_file.exists():
            return None
        try:
            payload = json.loads(cache_file.read_text(encoding="utf-8"))
        except ValueError:
            return None

        status_code = payload.get("status_code")
        if not isinstance(status_code, int) or status_code < 200 or status_code >= 300:
            return None

        payload_file = Path(payload.get("payload_path", ""))
        if payload_file.exists():
            return payload
        return None

    def persist(
        self,
        *,
        source: SourceConfig,
        fetch_result: FetchResult,
        parser_name: str,
        classification: str,
        confidence: float,
    ) -> dict[str, Any]:
        digest = hashlib.sha256(fetch_result.body).hexdigest()
        now = datetime.now(timezone.utc)
        folder = self.payload_path / source.domain / now.strftime("%Y") / now.strftime("%m") / now.strftime("%d")
        folder.mkdir(parents=True, exist_ok=True)

        payload_file = folder / f"{digest}.bin"
        is_duplicate = payload_file.exists()
        if not is_duplicate:
            payload_file.write_bytes(fetch_result.body)

        metadata = {
            "request_url": fetch_result.request_url,
            "payload_sha256": digest,
            "payload_path": str(payload_file),
            "content_length": len(fetch_result.body),
            "content_type": fetch_result.headers.get("content-type"),
            "status_code": fetch_result.status_code,
            "retrieved_at": now.isoformat(),
            "is_duplicate": is_duplicate,
            "parser_name": parser_name,
            "source_classification": classification,
            "source_confidence": confidence,
            "ssl_verification_enabled": source.verify_ssl,
            "error_message": fetch_result.error_message,
            "headers": fetch_result.headers,
        }

        self._url_cache_file(fetch_result.request_url).write_text(json.dumps(metadata, ensure_ascii=True), encoding="utf-8")
        return metadata
