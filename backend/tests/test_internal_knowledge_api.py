from __future__ import annotations

from datetime import date

from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import get_db_session
from app.knowledge.service import KnowledgeService
from app.knowledge.types import DocumentIngestRequest
from app.main import create_app


async def test_internal_knowledge_search_returns_citations(sqlite_async_session_factory) -> None:
    engine = sqlite_async_session_factory.kw["bind"]
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with sqlite_async_session_factory() as session:
        service = KnowledgeService()
        await service.ingest_document(
            session,
            DocumentIngestRequest(
                source_document_id=None,
                company_symbol="SNTS",
                source_domain="brvm.org",
                doc_type="annual_report",
                document_date=date(2024, 12, 31),
                document_checksum="xyz",
                source_confidence=0.95,
                text_content=" ".join(["Sonatel", "rapport", "resultat", "BRVM"] * 350),
            ),
        )

    app = create_app()

    async def _override_db():
        async with sqlite_async_session_factory() as session:
            yield session

    app.dependency_overrides[get_db_session] = _override_db

    with TestClient(app) as client:
        response = client.post(
            "/internal/knowledge/search",
            json={
                "query": "resultat Sonatel",
                "company_symbol": "SNTS",
                "year": 2024,
                "limit": 3,
            },
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["question"] == "resultat Sonatel"
    assert len(payload["passages"]) >= 1
