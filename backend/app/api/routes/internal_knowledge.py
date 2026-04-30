from __future__ import annotations

from dataclasses import dataclass

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.deps import require_endpoint_access
from app.db.session import get_db_session
from app.knowledge.service import KnowledgeService
from app.knowledge.types import SearchFilters

router = APIRouter(prefix="/internal/knowledge", tags=["internal-knowledge"])


class SearchRequest(BaseModel):
    query: str = Field(min_length=3)
    company_symbol: str | None = None
    year: int | None = None
    doc_type: str | None = None
    language: str | None = None
    source_domain: str | None = None
    limit: int = Field(default=5, ge=1, le=20)


@dataclass
class _ServiceContainer:
    knowledge_service: KnowledgeService


def _services() -> _ServiceContainer:
    return _ServiceContainer(knowledge_service=KnowledgeService())


@router.post("/search")
async def search_knowledge(
    payload: SearchRequest,
    _auth=Depends(require_endpoint_access("internal_knowledge.search")),
    db: AsyncSession = Depends(get_db_session),
    services: _ServiceContainer = Depends(_services),
) -> dict:
    filters = SearchFilters(
        company_symbol=payload.company_symbol,
        year=payload.year,
        doc_type=payload.doc_type,
        language=payload.language,
        source_domain=payload.source_domain,
        limit=payload.limit,
    )
    result = await services.knowledge_service.search_cited(
        db,
        query=payload.query,
        filters=filters,
        persist_citations=True,
    )
    return services.knowledge_service.serialize_citation_result(result)
