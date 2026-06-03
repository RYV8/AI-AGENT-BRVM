from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.orchestrator.service import AnalysisOrchestrator


@dataclass
class ServiceContainer:
    orchestrator: AnalysisOrchestrator


def get_services() -> ServiceContainer:
    return ServiceContainer(orchestrator=AnalysisOrchestrator())


def db_session_dependency() -> Depends:
    return Depends(get_db_session)


def service_dependency() -> Depends:
    return Depends(get_services)


SessionDep = Depends(get_db_session)
ServicesDep = Depends(get_services)
SessionType = AsyncSession
