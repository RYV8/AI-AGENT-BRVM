from __future__ import annotations

from app.ingestion.raw_store import RawPayloadStore
from app.ingestion.source_registry import get_source
from app.ingestion.types import FetchResult


def test_raw_store_persists_and_marks_duplicate(tmp_path) -> None:
    store = RawPayloadStore(tmp_path)
    source = get_source("brvm.org")

    result = FetchResult(
        request_url="https://www.brvm.org/api/prices/SNTS.csv",
        status_code=200,
        headers={"content-type": "text/csv"},
        body=b"date,open\n",
    )

    first = store.persist(
        source=source,
        fetch_result=result,
        parser_name=source.parser_name,
        classification=source.classification,
        confidence=source.trust_score,
    )
    second = store.persist(
        source=source,
        fetch_result=result,
        parser_name=source.parser_name,
        classification=source.classification,
        confidence=source.trust_score,
    )

    assert first["is_duplicate"] is False
    assert second["is_duplicate"] is True
    assert store.lookup(result.request_url) is not None


def test_raw_store_lookup_ignores_non_success_cache(tmp_path) -> None:
    store = RawPayloadStore(tmp_path)
    source = get_source("brvm.org")

    result = FetchResult(
        request_url="https://www.brvm.org/api/universe.csv",
        status_code=404,
        headers={"content-type": "text/html"},
        body=b"not found",
    )
    store.persist(
        source=source,
        fetch_result=result,
        parser_name=source.parser_name,
        classification=source.classification,
        confidence=source.trust_score,
    )

    assert store.lookup(result.request_url) is None
