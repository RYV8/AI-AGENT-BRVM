from __future__ import annotations

import re
import unicodedata
import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.academy.seed import ACADEMY_SEED, seed_id
from app.academy.profile_assessment import evaluate_investor_profile
from app.api.academy_schemas import (
    AcademyAdminCourseCreateRequest,
    AcademyAdminCourseResponse,
    AcademyAdminCourseUpdateRequest,
    AcademyAdminLessonCreateRequest,
    AcademyAdminLessonResponse,
    AcademyAdminLessonUpdateRequest,
    AcademyAdminOverviewResponse,
    AcademyAdminResourceCreateRequest,
    AcademyAdminResourceResponse,
    AcademyAdminResourceUpdateRequest,
    AcademyAdminTrackCreateRequest,
    AcademyAdminTrackResponse,
    AcademyAdminTrackUpdateRequest,
    AcademyContinueLearningResponse,
    AcademyCourseCardResponse,
    AcademyCourseDetailResponse,
    AcademyCourseProgressResponse,
    AcademyCourseProgressUpdateRequest,
    AcademyDashboardResponse,
    AcademyDashboardSummaryResponse,
    AcademyInvestorProfileAssessmentResponse,
    AcademyInvestorProfileAssessmentStateResponse,
    AcademyInvestorProfileAnswers,
    AcademyInvestorProfileRecommendationResponse,
    AcademyLessonDetailResponse,
    AcademyLessonProgressResponse,
    AcademyLessonProgressUpdateRequest,
    AcademyLessonSummaryResponse,
    AcademyProgressMutationResponse,
    AcademyResourceResponse,
    AcademyTrackListResponse,
    AcademyTrackResponse,
)
from app.api.rate_limit import enforce_rate_limit
from app.auth.deps import get_current_authenticated_user, require_endpoint_access, require_role
from app.auth.service import AuthenticatedUser
from app.api.schemas import APIMessage
from app.db.models import (
    TrainingCourse,
    TrainingLesson,
    TrainingResource,
    TrainingTrack,
    InvestorProfileAssessment,
    UserPreference,
    UserTrainingCourseProgress,
    UserTrainingLessonProgress,
)
from app.db.session import get_db_session

learner_router = APIRouter(prefix="/api/v1/app/academy", tags=["academy-app"])
admin_router = APIRouter(
    prefix="/api/v1/admin/academy",
    tags=["academy-admin"],
    dependencies=[Depends(require_endpoint_access("academy.admin"))],
)

DEFAULT_USER_KEY = "invite"
VALID_PROGRESS_STATUSES = {"not_started", "in_progress", "completed"}


@dataclass(slots=True)
class AcademyState:
    tracks: list[TrainingTrack]
    courses: list[TrainingCourse]
    lessons: list[TrainingLesson]
    resources: list[TrainingResource]
    course_progress: list[UserTrainingCourseProgress]
    lesson_progress: list[UserTrainingLessonProgress]
    track_by_id: dict[str, TrainingTrack]
    course_by_id: dict[str, TrainingCourse]
    course_by_slug: dict[str, TrainingCourse]
    lesson_by_id: dict[str, TrainingLesson]
    lesson_by_slug: dict[tuple[str, str], TrainingLesson]
    courses_by_track_id: dict[str, list[TrainingCourse]]
    lessons_by_course_id: dict[str, list[TrainingLesson]]
    resources_by_lesson_id: dict[str, list[TrainingResource]]
    course_progress_by_course_id: dict[str, UserTrainingCourseProgress]
    lesson_progress_by_lesson_id: dict[str, UserTrainingLessonProgress]


def _normalize_slug(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    normalized = re.sub(r"[^a-zA-Z0-9]+", "-", normalized).strip("-").lower()
    return normalized or str(uuid.uuid4())


def _normalize_user_key(value: str | None) -> str:
    raw = (value or DEFAULT_USER_KEY).strip().lower()
    raw = re.sub(r"[^a-z0-9._-]+", "-", raw)
    return raw[:160] or DEFAULT_USER_KEY


def _legacy_user_key_for_auth(auth: AuthenticatedUser | None) -> str | None:
    if auth is None:
        return None
    return _normalize_user_key(auth.profile.email or auth.profile.supabase_user_id)


def _progress_status(status: str | None, completion_percent: float | None) -> tuple[str, float]:
    percent = round(float(completion_percent or 0.0), 2)
    percent = max(0.0, min(100.0, percent))

    if status in VALID_PROGRESS_STATUSES:
        resolved = status
    elif percent >= 100:
        resolved = "completed"
    elif percent > 0:
        resolved = "in_progress"
    else:
        resolved = "not_started"

    if resolved == "completed":
        percent = 100.0
    elif resolved == "not_started" and percent > 0:
        resolved = "in_progress"

    return resolved, percent


_PROGRESS_STATUS_ORDER = {
    "not_started": 0,
    "in_progress": 1,
    "completed": 2,
}


def _progress_datetime(value: datetime | None) -> datetime:
    return value or datetime.min.replace(tzinfo=timezone.utc)


def _latest_progress_value(
    rows: list[UserTrainingCourseProgress | UserTrainingLessonProgress],
    attribute: str,
) -> str | int | None:
    ordered = sorted(rows, key=lambda item: _progress_datetime(item.updated_at or item.created_at), reverse=True)
    for row in ordered:
        value = getattr(row, attribute)
        if value is not None:
            return value
    return None


async def _resolve_course_progress_row(
    session: AsyncSession,
    *,
    user_profile_id: str,
    legacy_user_key: str,
    course_id: str,
) -> UserTrainingCourseProgress | None:
    rows = list(
        (
            await session.scalars(
                select(UserTrainingCourseProgress).where(
                    or_(
                        UserTrainingCourseProgress.user_profile_id == user_profile_id,
                        (UserTrainingCourseProgress.user_profile_id.is_(None))
                        & (UserTrainingCourseProgress.user_key == legacy_user_key),
                    ),
                    UserTrainingCourseProgress.course_id == course_id,
                )
            )
        ).all()
    )
    if not rows:
        return None

    primary = next((row for row in rows if row.user_profile_id == user_profile_id), None)
    if primary is None:
        primary = max(rows, key=lambda item: _progress_datetime(item.updated_at or item.created_at))

    best_status, best_percent = max(
        (_progress_status(row.status, row.completion_percent) for row in rows),
        key=lambda item: (item[1], _PROGRESS_STATUS_ORDER[item[0]]),
    )

    primary.user_profile_id = user_profile_id
    primary.user_key = legacy_user_key
    primary.status = best_status
    primary.completion_percent = best_percent
    primary.started_at = min((row.started_at for row in rows if row.started_at is not None), default=None)
    primary.completed_at = (
        max((row.completed_at for row in rows if row.completed_at is not None), default=None)
        if best_status == "completed"
        else None
    )
    primary.last_lesson_id = _latest_progress_value(rows, "last_lesson_id")

    for row in rows:
        if row.id != primary.id:
            await session.delete(row)
    await session.flush()
    return primary


async def _resolve_lesson_progress_row(
    session: AsyncSession,
    *,
    user_profile_id: str,
    legacy_user_key: str,
    lesson_id: str,
) -> UserTrainingLessonProgress | None:
    rows = list(
        (
            await session.scalars(
                select(UserTrainingLessonProgress).where(
                    or_(
                        UserTrainingLessonProgress.user_profile_id == user_profile_id,
                        (UserTrainingLessonProgress.user_profile_id.is_(None))
                        & (UserTrainingLessonProgress.user_key == legacy_user_key),
                    ),
                    UserTrainingLessonProgress.lesson_id == lesson_id,
                )
            )
        ).all()
    )
    if not rows:
        return None

    primary = next((row for row in rows if row.user_profile_id == user_profile_id), None)
    if primary is None:
        primary = max(rows, key=lambda item: _progress_datetime(item.updated_at or item.created_at))

    best_status, best_percent = max(
        (_progress_status(row.status, row.completion_percent) for row in rows),
        key=lambda item: (item[1], _PROGRESS_STATUS_ORDER[item[0]]),
    )

    primary.user_profile_id = user_profile_id
    primary.user_key = legacy_user_key
    primary.status = best_status
    primary.completion_percent = best_percent
    primary.started_at = min((row.started_at for row in rows if row.started_at is not None), default=None)
    primary.completed_at = (
        max((row.completed_at for row in rows if row.completed_at is not None), default=None)
        if best_status == "completed"
        else None
    )
    primary.last_position_seconds = _latest_progress_value(rows, "last_position_seconds")
    primary.last_page = _latest_progress_value(rows, "last_page")

    for row in rows:
        if row.id != primary.id:
            await session.delete(row)
    await session.flush()
    return primary


def _is_lesson_complete(progress: UserTrainingLessonProgress | None) -> bool:
    if progress is None:
        return False
    return progress.status == "completed" or progress.completion_percent >= 100


def _is_lesson_started(progress: UserTrainingLessonProgress | None) -> bool:
    if progress is None:
        return False
    return progress.status != "not_started" or progress.completion_percent > 0


def _pick_next_lesson_slug(
    lessons: list[TrainingLesson], lesson_progress_by_lesson_id: dict[str, UserTrainingLessonProgress]
) -> str | None:
    if not lessons:
        return None

    for lesson in lessons:
        if not _is_lesson_complete(lesson_progress_by_lesson_id.get(lesson.id)):
            return lesson.slug
    return None


def _build_lesson_progress_response(progress: UserTrainingLessonProgress | None) -> AcademyLessonProgressResponse | None:
    if progress is None:
        return None
    return AcademyLessonProgressResponse(
        lesson_id=progress.lesson_id,
        status=progress.status,
        completion_percent=progress.completion_percent,
        last_position_seconds=progress.last_position_seconds,
        last_page=progress.last_page,
        started_at=progress.started_at,
        completed_at=progress.completed_at,
    )


def _build_course_progress_response(progress: UserTrainingCourseProgress | None) -> AcademyCourseProgressResponse | None:
    if progress is None:
        return None
    return AcademyCourseProgressResponse(
        course_id=progress.course_id,
        status=progress.status,
        completion_percent=progress.completion_percent,
        started_at=progress.started_at,
        completed_at=progress.completed_at,
        last_lesson_id=progress.last_lesson_id,
    )


def _build_resource_response(resource: TrainingResource) -> AcademyResourceResponse:
    return AcademyResourceResponse(
        id=resource.id,
        lesson_id=resource.lesson_id,
        resource_type=resource.resource_type,
        title=resource.title,
        description=resource.description,
        url=resource.url,
        mime_type=resource.mime_type,
        duration_seconds=resource.duration_seconds,
        order_index=resource.order_index,
        is_downloadable=resource.is_downloadable,
        is_validation_resource=_is_validation_resource(resource),
    )


def _is_validation_resource(resource: TrainingResource) -> bool:
    title = resource.title.strip().lower()
    return any(
        token in title
        for token in (
            "quiz final",
            "simulation",
            "tests de resistance",
            "construction et defense",
        )
    )


def _build_admin_resource_response(resource: TrainingResource) -> AcademyAdminResourceResponse:
    return AcademyAdminResourceResponse(
        id=resource.id,
        lesson_id=resource.lesson_id,
        resource_type=resource.resource_type,
        title=resource.title,
        description=resource.description,
        url=resource.url,
        mime_type=resource.mime_type,
        duration_seconds=resource.duration_seconds,
        order_index=resource.order_index,
        is_downloadable=resource.is_downloadable,
        is_published=resource.is_published,
        is_validation_resource=_is_validation_resource(resource),
    )


def _build_lesson_summary(
    lesson: TrainingLesson,
    resources: list[TrainingResource],
    lesson_progress: UserTrainingLessonProgress | None,
) -> AcademyLessonSummaryResponse:
    return AcademyLessonSummaryResponse(
        id=lesson.id,
        slug=lesson.slug,
        title=lesson.title,
        summary=lesson.summary,
        estimated_duration_minutes=lesson.estimated_duration_minutes,
        order_index=lesson.order_index,
        resource_count=len(resources),
        resources=[_build_resource_response(resource) for resource in resources],
        progress=_build_lesson_progress_response(lesson_progress),
    )


def _derive_course_progress(
    lessons: list[TrainingLesson],
    lesson_progress_by_lesson_id: dict[str, UserTrainingLessonProgress],
    stored_progress: UserTrainingCourseProgress | None,
) -> tuple[str, float, int, str | None]:
    total_lessons = len(lessons)
    if total_lessons == 0:
        return "not_started", 0.0, 0, None

    completed = 0
    started = False
    for lesson in lessons:
        progress = lesson_progress_by_lesson_id.get(lesson.id)
        if _is_lesson_complete(progress):
            completed += 1
        if _is_lesson_started(progress):
            started = True

    if stored_progress is not None:
        status = stored_progress.status
        percent = stored_progress.completion_percent
    else:
        percent = round((completed / total_lessons) * 100, 2)
        if completed == total_lessons:
            status = "completed"
        elif started:
            status = "in_progress"
        else:
            status = "not_started"

    return status, percent, completed, _pick_next_lesson_slug(lessons, lesson_progress_by_lesson_id)


def _build_course_card(
    course: TrainingCourse,
    track: TrainingTrack,
    lessons: list[TrainingLesson],
    stored_progress: UserTrainingCourseProgress | None,
    lesson_progress_by_lesson_id: dict[str, UserTrainingLessonProgress],
    resources_by_lesson_id: dict[str, list[TrainingResource]],
) -> AcademyCourseCardResponse:
    status, percent, completed_lessons, next_lesson_slug = _derive_course_progress(
        lessons,
        lesson_progress_by_lesson_id,
        stored_progress,
    )
    validation_resource_count = sum(
        1
        for lesson in lessons
        for resource in resources_by_lesson_id.get(lesson.id, [])
        if _is_validation_resource(resource)
    )
    return AcademyCourseCardResponse(
        id=course.id,
        track_id=track.id,
        track_slug=track.slug,
        track_title=track.title,
        slug=course.slug,
        title=course.title,
        description=course.description,
        overview=course.overview,
        cover_image_url=course.cover_image_url,
        estimated_duration_minutes=course.estimated_duration_minutes,
        order_index=course.order_index,
        lesson_count=len(lessons),
        completed_lesson_count=completed_lessons,
        validation_resource_count=validation_resource_count,
        progress_percent=percent,
        status=status,
        next_lesson_slug=next_lesson_slug,
    )


def _build_track_response(
    track: TrainingTrack,
    course_cards: list[AcademyCourseCardResponse],
) -> AcademyTrackResponse:
    return AcademyTrackResponse(
        id=track.id,
        slug=track.slug,
        title=track.title,
        description=track.description,
        level=track.level,
        callout=track.callout,
        order_index=track.order_index,
        course_count=len(course_cards),
        total_duration_minutes=sum(course.estimated_duration_minutes for course in course_cards),
        courses=course_cards,
    )


def _build_admin_lesson_response(
    lesson: TrainingLesson,
    resources: list[TrainingResource],
) -> AcademyAdminLessonResponse:
    return AcademyAdminLessonResponse(
        id=lesson.id,
        course_id=lesson.course_id,
        slug=lesson.slug,
        title=lesson.title,
        summary=lesson.summary,
        content_markdown=lesson.content_markdown,
        estimated_duration_minutes=lesson.estimated_duration_minutes,
        order_index=lesson.order_index,
        is_published=lesson.is_published,
        resources=[_build_admin_resource_response(resource) for resource in resources],
    )


def _build_admin_course_response(
    course: TrainingCourse,
    track_title: str,
    lessons: list[TrainingLesson],
    resources_by_lesson_id: dict[str, list[TrainingResource]],
) -> AcademyAdminCourseResponse:
    return AcademyAdminCourseResponse(
        id=course.id,
        track_id=course.track_id,
        track_title=track_title,
        slug=course.slug,
        title=course.title,
        description=course.description,
        overview=course.overview,
        cover_image_url=course.cover_image_url,
        estimated_duration_minutes=course.estimated_duration_minutes,
        order_index=course.order_index,
        is_published=course.is_published,
        lessons=[
            _build_admin_lesson_response(lesson, resources_by_lesson_id.get(lesson.id, []))
            for lesson in lessons
        ],
    )


def _build_admin_track_response(
    track: TrainingTrack,
    courses: list[AcademyAdminCourseResponse],
) -> AcademyAdminTrackResponse:
    return AcademyAdminTrackResponse(
        id=track.id,
        slug=track.slug,
        title=track.title,
        description=track.description,
        level=track.level,
        callout=track.callout,
        order_index=track.order_index,
        is_published=track.is_published,
        courses=courses,
    )


async def _ensure_academy_seeded(session: AsyncSession) -> None:
    existing = int((await session.scalar(select(func.count()).select_from(TrainingTrack))) or 0)
    if existing > 0:
        return

    try:
        for track_index, track_data in enumerate(ACADEMY_SEED, start=1):
            track_id = seed_id("track", track_data["slug"])
            session.add(
                TrainingTrack(
                    id=track_id,
                    slug=track_data["slug"],
                    title=track_data["title"],
                    description=track_data["description"],
                    level=track_data["level"],
                    callout=track_data["callout"],
                    order_index=track_data.get("order_index", track_index),
                    is_published=True,
                )
            )
            await session.flush()

            for course_index, course_data in enumerate(track_data.get("courses", []), start=1):
                course_id = seed_id("course", track_data["slug"], course_data["slug"])
                session.add(
                    TrainingCourse(
                        id=course_id,
                        track_id=track_id,
                        slug=course_data["slug"],
                        title=course_data["title"],
                        description=course_data["description"],
                        overview=course_data["overview"],
                        cover_image_url=course_data.get("cover_image_url"),
                        estimated_duration_minutes=course_data.get("estimated_duration_minutes", 0),
                        order_index=course_data.get("order_index", course_index),
                        is_published=True,
                    )
                )
                await session.flush()

                for lesson_index, lesson_data in enumerate(course_data.get("lessons", []), start=1):
                    lesson_id = seed_id("lesson", track_data["slug"], course_data["slug"], lesson_data["slug"])
                    session.add(
                        TrainingLesson(
                            id=lesson_id,
                            course_id=course_id,
                            slug=lesson_data["slug"],
                            title=lesson_data["title"],
                            summary=lesson_data["summary"],
                            content_markdown=lesson_data["content_markdown"],
                            estimated_duration_minutes=lesson_data.get("estimated_duration_minutes", 0),
                            order_index=lesson_data.get("order_index", lesson_index),
                            is_published=True,
                        )
                    )
                    await session.flush()

                    for resource_index, resource_data in enumerate(lesson_data.get("resources", []), start=1):
                        session.add(
                            TrainingResource(
                                id=seed_id(
                                    "resource",
                                    track_data["slug"],
                                    course_data["slug"],
                                    lesson_data["slug"],
                                    str(resource_index),
                                ),
                                lesson_id=lesson_id,
                                resource_type=resource_data["resource_type"],
                                title=resource_data["title"],
                                description=resource_data.get("description"),
                                url=resource_data["url"],
                                mime_type=resource_data.get("mime_type"),
                                duration_seconds=resource_data.get("duration_seconds"),
                                order_index=resource_data.get("order_index", resource_index),
                                is_downloadable=resource_data.get("is_downloadable", False),
                                is_published=True,
                            )
                        )

        await session.commit()
    except IntegrityError:
        await session.rollback()
        existing = int((await session.scalar(select(func.count()).select_from(TrainingTrack))) or 0)
        if existing > 0:
            return
        raise


async def _load_state(
    session: AsyncSession,
    *,
    user_profile_id: str | None = None,
    legacy_user_key: str | None = None,
    include_unpublished: bool = False,
) -> AcademyState:
    track_query = select(TrainingTrack).order_by(TrainingTrack.order_index.asc(), TrainingTrack.created_at.asc())
    if not include_unpublished:
        track_query = track_query.where(TrainingTrack.is_published.is_(True))
    tracks = list((await session.scalars(track_query)).all())
    track_ids = [track.id for track in tracks]

    course_query = select(TrainingCourse).order_by(TrainingCourse.order_index.asc(), TrainingCourse.created_at.asc())
    if track_ids:
        course_query = course_query.where(TrainingCourse.track_id.in_(track_ids))
    else:
        course_query = course_query.where(TrainingCourse.id == "__missing__")
    if not include_unpublished:
        course_query = course_query.where(TrainingCourse.is_published.is_(True))
    courses = list((await session.scalars(course_query)).all())
    course_ids = [course.id for course in courses]

    lesson_query = select(TrainingLesson).order_by(TrainingLesson.order_index.asc(), TrainingLesson.created_at.asc())
    if course_ids:
        lesson_query = lesson_query.where(TrainingLesson.course_id.in_(course_ids))
    else:
        lesson_query = lesson_query.where(TrainingLesson.id == "__missing__")
    if not include_unpublished:
        lesson_query = lesson_query.where(TrainingLesson.is_published.is_(True))
    lessons = list((await session.scalars(lesson_query)).all())
    lesson_ids = [lesson.id for lesson in lessons]

    resource_query = select(TrainingResource).order_by(TrainingResource.order_index.asc(), TrainingResource.created_at.asc())
    if lesson_ids:
        resource_query = resource_query.where(TrainingResource.lesson_id.in_(lesson_ids))
    else:
        resource_query = resource_query.where(TrainingResource.id == "__missing__")
    if not include_unpublished:
        resource_query = resource_query.where(TrainingResource.is_published.is_(True))
    resources = list((await session.scalars(resource_query)).all())

    course_progress: list[UserTrainingCourseProgress] = []
    lesson_progress: list[UserTrainingLessonProgress] = []
    if course_ids and (user_profile_id or legacy_user_key):
        conditions = []
        if user_profile_id:
            conditions.append(UserTrainingCourseProgress.user_profile_id == user_profile_id)
        if legacy_user_key:
            conditions.append(
                (UserTrainingCourseProgress.user_profile_id.is_(None))
                & (UserTrainingCourseProgress.user_key == legacy_user_key)
            )
        rows = list(
            (
                await session.scalars(
                    select(UserTrainingCourseProgress).where(
                        or_(*conditions),
                        UserTrainingCourseProgress.course_id.in_(course_ids),
                    )
                )
            ).all()
        )
        deduped: dict[str, UserTrainingCourseProgress] = {}
        for row in rows:
            existing = deduped.get(row.course_id)
            if existing is None or (row.user_profile_id is not None and existing.user_profile_id is None):
                deduped[row.course_id] = row
        course_progress = list(deduped.values())
    if lesson_ids and (user_profile_id or legacy_user_key):
        conditions = []
        if user_profile_id:
            conditions.append(UserTrainingLessonProgress.user_profile_id == user_profile_id)
        if legacy_user_key:
            conditions.append(
                (UserTrainingLessonProgress.user_profile_id.is_(None))
                & (UserTrainingLessonProgress.user_key == legacy_user_key)
            )
        rows = list(
            (
                await session.scalars(
                    select(UserTrainingLessonProgress).where(
                        or_(*conditions),
                        UserTrainingLessonProgress.lesson_id.in_(lesson_ids),
                    )
                )
            ).all()
        )
        deduped: dict[str, UserTrainingLessonProgress] = {}
        for row in rows:
            existing = deduped.get(row.lesson_id)
            if existing is None or (row.user_profile_id is not None and existing.user_profile_id is None):
                deduped[row.lesson_id] = row
        lesson_progress = list(deduped.values())

    courses_by_track_id: dict[str, list[TrainingCourse]] = defaultdict(list)
    for course in courses:
        courses_by_track_id[course.track_id].append(course)

    lessons_by_course_id: dict[str, list[TrainingLesson]] = defaultdict(list)
    for lesson in lessons:
        lessons_by_course_id[lesson.course_id].append(lesson)

    resources_by_lesson_id: dict[str, list[TrainingResource]] = defaultdict(list)
    for resource in resources:
        resources_by_lesson_id[resource.lesson_id].append(resource)

    return AcademyState(
        tracks=tracks,
        courses=courses,
        lessons=lessons,
        resources=resources,
        course_progress=course_progress,
        lesson_progress=lesson_progress,
        track_by_id={track.id: track for track in tracks},
        course_by_id={course.id: course for course in courses},
        course_by_slug={course.slug: course for course in courses},
        lesson_by_id={lesson.id: lesson for lesson in lessons},
        lesson_by_slug={(lesson.course_id, lesson.slug): lesson for lesson in lessons},
        courses_by_track_id=courses_by_track_id,
        lessons_by_course_id=lessons_by_course_id,
        resources_by_lesson_id=resources_by_lesson_id,
        course_progress_by_course_id={item.course_id: item for item in course_progress},
        lesson_progress_by_lesson_id={item.lesson_id: item for item in lesson_progress},
    )


def _build_track_responses(state: AcademyState) -> list[AcademyTrackResponse]:
    tracks: list[AcademyTrackResponse] = []
    for track in state.tracks:
        course_cards = [
            _build_course_card(
                course,
                track,
                state.lessons_by_course_id.get(course.id, []),
                state.course_progress_by_course_id.get(course.id),
                state.lesson_progress_by_lesson_id,
                state.resources_by_lesson_id,
            )
            for course in state.courses_by_track_id.get(track.id, [])
        ]
        tracks.append(_build_track_response(track, course_cards))
    return tracks


def _build_dashboard(
    user_key: str,
    state: AcademyState,
) -> AcademyDashboardResponse:
    tracks = _build_track_responses(state)
    all_courses = [course for track in tracks for course in track.courses]
    all_lessons = state.lessons

    courses_started = sum(1 for course in all_courses if course.status != "not_started")
    courses_completed = sum(1 for course in all_courses if course.status == "completed")
    lessons_completed = sum(1 for lesson in all_lessons if _is_lesson_complete(state.lesson_progress_by_lesson_id.get(lesson.id)))
    global_progress = round(sum(course.progress_percent for course in all_courses) / len(all_courses), 2) if all_courses else 0.0

    continue_learning: AcademyContinueLearningResponse | None = None
    for track in tracks:
        for course in track.courses:
            if course.status == "in_progress" and course.next_lesson_slug:
                lesson = next(
                    (item for item in state.lessons_by_course_id.get(course.id, []) if item.slug == course.next_lesson_slug),
                    None,
                )
                if lesson is not None:
                    continue_learning = AcademyContinueLearningResponse(
                        course_slug=course.slug,
                        course_title=course.title,
                        lesson_slug=lesson.slug,
                        lesson_title=lesson.title,
                        track_title=track.title,
                        progress_percent=course.progress_percent,
                    )
                    break
        if continue_learning is not None:
            break

    if continue_learning is None:
        for track in tracks:
            for course in track.courses:
                if course.next_lesson_slug:
                    lesson = next(
                        (item for item in state.lessons_by_course_id.get(course.id, []) if item.slug == course.next_lesson_slug),
                        None,
                    )
                    if lesson is not None:
                        continue_learning = AcademyContinueLearningResponse(
                            course_slug=course.slug,
                            course_title=course.title,
                            lesson_slug=lesson.slug,
                            lesson_title=lesson.title,
                            track_title=track.title,
                            progress_percent=course.progress_percent,
                        )
                        break
            if continue_learning is not None:
                break

    return AcademyDashboardResponse(
        user_key=user_key,
        summary=AcademyDashboardSummaryResponse(
            courses_started=courses_started,
            courses_completed=courses_completed,
            lessons_completed=lessons_completed,
            global_progress_percent=global_progress,
        ),
        continue_learning=continue_learning,
        tracks=tracks,
    )


def _build_investor_profile_assessment_response(
    row: InvestorProfileAssessment,
) -> AcademyInvestorProfileAssessmentResponse:
    data = row.assessment_json if isinstance(row.assessment_json, dict) else {}
    answers = data.get("answers") if isinstance(data.get("answers"), dict) else {}
    recommendations = [
        AcademyInvestorProfileRecommendationResponse(
            slug=str(item.get("slug") or "").strip(),
            title=str(item.get("title") or "").strip(),
            reason=str(item.get("reason") or "").strip(),
        )
        for item in data.get("recommendations", [])
        if isinstance(item, dict)
    ]
    return AcademyInvestorProfileAssessmentResponse(
        answers=AcademyInvestorProfileAnswers.model_validate(answers),
        score=int(data.get("score") or 0),
        max_score=int(data.get("max_score") or 20),
        risk_profile=str(data.get("risk_profile") or "equilibre"),
        risk_profile_label=str(data.get("risk_profile_label") or "Equilibre"),
        investment_style=str(data.get("investment_style") or "revenu_regulier"),
        investment_style_label=str(data.get("investment_style_label") or "Revenu regulier"),
        style_hint=str(data.get("style_hint") or ""),
        recommendations=recommendations,
        completed_at=row.completed_at,
        saved=True,
    )


def _build_investor_profile_assessment_snapshot(
    answers: AcademyInvestorProfileAnswers,
    evaluation,
    completed_at: datetime,
) -> dict[str, object]:
    return {
        "answers": answers.model_dump(),
        "score": evaluation.score,
        "max_score": evaluation.max_score,
        "risk_profile": evaluation.risk_profile,
        "risk_profile_label": evaluation.risk_profile_label,
        "investment_style": evaluation.investment_style,
        "investment_style_label": evaluation.investment_style_label,
        "style_hint": evaluation.style_hint,
        "recommendations": [
            {"slug": item.slug, "title": item.title, "reason": item.reason}
            for item in evaluation.recommendations
        ],
        "completed_at": completed_at.isoformat(),
    }


async def _get_latest_investor_profile_assessment(
    session: AsyncSession,
    *,
    profile_id: str,
) -> InvestorProfileAssessment | None:
    return await session.scalar(
        select(InvestorProfileAssessment)
        .where(InvestorProfileAssessment.user_profile_id == profile_id)
        .order_by(InvestorProfileAssessment.updated_at.desc(), InvestorProfileAssessment.completed_at.desc())
    )


async def _recalculate_course_progress(
    session: AsyncSession,
    *,
    user_profile_id: str,
    legacy_user_key: str,
    course: TrainingCourse,
) -> UserTrainingCourseProgress:
    lessons = list(
        (
            await session.scalars(
                select(TrainingLesson)
                .where(TrainingLesson.course_id == course.id)
                .order_by(TrainingLesson.order_index.asc(), TrainingLesson.created_at.asc())
            )
        ).all()
    )
    lesson_ids = [lesson.id for lesson in lessons]
    lesson_progress_rows: list[UserTrainingLessonProgress] = []
    if lesson_ids:
        rows = list(
            (
                await session.scalars(
                    select(UserTrainingLessonProgress).where(
                        or_(
                            UserTrainingLessonProgress.user_profile_id == user_profile_id,
                            (UserTrainingLessonProgress.user_profile_id.is_(None))
                            & (UserTrainingLessonProgress.user_key == legacy_user_key),
                        ),
                        UserTrainingLessonProgress.lesson_id.in_(lesson_ids),
                    )
                )
            ).all()
        )
        deduped: dict[str, UserTrainingLessonProgress] = {}
        for row in rows:
            existing = deduped.get(row.lesson_id)
            if existing is None or (row.user_profile_id is not None and existing.user_profile_id is None):
                deduped[row.lesson_id] = row
        lesson_progress_rows = list(deduped.values())
    lesson_progress_by_lesson_id = {row.lesson_id: row for row in lesson_progress_rows}

    total_lessons = len(lessons)
    completed_lessons = sum(1 for lesson in lessons if _is_lesson_complete(lesson_progress_by_lesson_id.get(lesson.id)))
    started_rows = [row for row in lesson_progress_rows if _is_lesson_started(row)]
    if total_lessons == 0:
        status_value, completion_value = "not_started", 0.0
    elif completed_lessons == total_lessons:
        status_value, completion_value = "completed", 100.0
    elif started_rows:
        status_value = "in_progress"
        completion_value = round((completed_lessons / total_lessons) * 100, 2)
    else:
        status_value, completion_value = "not_started", 0.0

    latest_row = max(started_rows, key=lambda row: row.updated_at or row.created_at, default=None)
    started_at = min((row.started_at for row in started_rows if row.started_at is not None), default=None)
    completed_at = None
    if status_value == "completed":
        completed_at = max((row.completed_at for row in lesson_progress_rows if row.completed_at is not None), default=datetime.now(timezone.utc))

    progress = await _resolve_course_progress_row(
        session,
        user_profile_id=user_profile_id,
        legacy_user_key=legacy_user_key,
        course_id=course.id,
    )
    if progress is None:
        progress = UserTrainingCourseProgress(
            user_key=legacy_user_key,
            user_profile_id=user_profile_id,
            course_id=course.id,
        )
        session.add(progress)

    progress.status = status_value
    progress.completion_percent = completion_value
    progress.last_lesson_id = latest_row.lesson_id if latest_row is not None else (lessons[0].id if lessons else None)
    progress.started_at = started_at
    progress.completed_at = completed_at
    await session.flush()
    return progress


async def _get_track_or_404(session: AsyncSession, track_id: str) -> TrainingTrack:
    track = await session.get(TrainingTrack, track_id)
    if track is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "academy_track_not_found"})
    return track


async def _get_course_or_404(session: AsyncSession, course_id: str) -> TrainingCourse:
    course = await session.get(TrainingCourse, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "academy_course_not_found"})
    return course


async def _get_lesson_or_404(session: AsyncSession, lesson_id: str) -> TrainingLesson:
    lesson = await session.get(TrainingLesson, lesson_id)
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "academy_lesson_not_found"})
    return lesson


async def _get_resource_or_404(session: AsyncSession, resource_id: str) -> TrainingResource:
    resource = await session.get(TrainingResource, resource_id)
    if resource is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "academy_resource_not_found"})
    return resource


async def _build_admin_overview(session: AsyncSession) -> AcademyAdminOverviewResponse:
    state = await _load_state(session, include_unpublished=True)
    tracks: list[AcademyAdminTrackResponse] = []
    for track in state.tracks:
        admin_courses = [
            _build_admin_course_response(
                course,
                track.title,
                state.lessons_by_course_id.get(course.id, []),
                state.resources_by_lesson_id,
            )
            for course in state.courses_by_track_id.get(track.id, [])
        ]
        tracks.append(_build_admin_track_response(track, admin_courses))
    return AcademyAdminOverviewResponse(tracks=tracks)


def _find_admin_track(overview: AcademyAdminOverviewResponse, track_id: str) -> AcademyAdminTrackResponse:
    for track in overview.tracks:
        if track.id == track_id:
            return track
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "academy_track_not_found"})


def _find_admin_course(overview: AcademyAdminOverviewResponse, course_id: str) -> AcademyAdminCourseResponse:
    for track in overview.tracks:
        for course in track.courses:
            if course.id == course_id:
                return course
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "academy_course_not_found"})


def _find_admin_lesson(overview: AcademyAdminOverviewResponse, lesson_id: str) -> AcademyAdminLessonResponse:
    for track in overview.tracks:
        for course in track.courses:
            for lesson in course.lessons:
                if lesson.id == lesson_id:
                    return lesson
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "academy_lesson_not_found"})


def _find_admin_resource(overview: AcademyAdminOverviewResponse, resource_id: str) -> AcademyAdminResourceResponse:
    for track in overview.tracks:
        for course in track.courses:
            for lesson in course.lessons:
                for resource in lesson.resources:
                    if resource.id == resource_id:
                        return resource
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "academy_resource_not_found"})


@learner_router.get("/tracks", response_model=AcademyTrackListResponse)
async def get_academy_tracks(
    request: Request,
    _auth: AuthenticatedUser | None = Depends(require_endpoint_access("academy.tracks")),
    auth: AuthenticatedUser | None = Depends(get_current_authenticated_user),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyTrackListResponse:
    enforce_rate_limit(request, scope="academy_tracks", limit=180, window_seconds=60)
    await _ensure_academy_seeded(db)
    legacy_user_key = _legacy_user_key_for_auth(auth)
    state = await _load_state(
        db,
        user_profile_id=auth.profile.id if auth else None,
        legacy_user_key=legacy_user_key,
    )
    return AcademyTrackListResponse(user_key=legacy_user_key or DEFAULT_USER_KEY, tracks=_build_track_responses(state))


@learner_router.get("/dashboard", response_model=AcademyDashboardResponse)
async def get_academy_dashboard(
    request: Request,
    auth: AuthenticatedUser = Depends(require_endpoint_access("academy.dashboard")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyDashboardResponse:
    enforce_rate_limit(request, scope="academy_dashboard", limit=180, window_seconds=60)
    await _ensure_academy_seeded(db)
    legacy_user_key = _legacy_user_key_for_auth(auth) or DEFAULT_USER_KEY
    state = await _load_state(db, user_profile_id=auth.profile.id, legacy_user_key=legacy_user_key)
    return _build_dashboard(legacy_user_key, state)


@learner_router.get("/investor-profile-assessment/latest", response_model=AcademyInvestorProfileAssessmentStateResponse)
async def get_investor_profile_assessment_state(
    request: Request,
    auth: AuthenticatedUser | None = Depends(get_current_authenticated_user),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyInvestorProfileAssessmentStateResponse:
    enforce_rate_limit(request, scope="academy_investor_profile_assessment_state", limit=180, window_seconds=60)
    await _ensure_academy_seeded(db)

    if auth is None:
        return AcademyInvestorProfileAssessmentStateResponse()

    row = await _get_latest_investor_profile_assessment(db, profile_id=auth.profile.id)
    return AcademyInvestorProfileAssessmentStateResponse(
        latest_assessment=_build_investor_profile_assessment_response(row) if row is not None else None,
    )


@learner_router.post("/investor-profile-assessment", response_model=AcademyInvestorProfileAssessmentResponse)
async def submit_investor_profile_assessment(
    request: Request,
    payload: AcademyInvestorProfileAnswers,
    auth: AuthenticatedUser | None = Depends(get_current_authenticated_user),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyInvestorProfileAssessmentResponse:
    enforce_rate_limit(request, scope="academy_investor_profile_assessment_submit", limit=120, window_seconds=60)
    await _ensure_academy_seeded(db)

    evaluation = evaluate_investor_profile(payload.model_dump())
    completed_at = datetime.now(timezone.utc)
    saved = auth is not None

    if auth is not None:
        row = await _get_latest_investor_profile_assessment(db, profile_id=auth.profile.id)
        if row is None:
            row = InvestorProfileAssessment(
                user_profile_id=auth.profile.id,
                assessment_json={},
                completed_at=completed_at,
            )
            db.add(row)

        snapshot = _build_investor_profile_assessment_snapshot(payload, evaluation, completed_at)
        row.assessment_json = snapshot
        row.completed_at = completed_at

        preferences = await db.scalar(select(UserPreference).where(UserPreference.user_profile_id == auth.profile.id))
        if preferences is None:
            preferences = UserPreference(user_profile_id=auth.profile.id)
            db.add(preferences)
        preferences.risk_profile = evaluation.risk_profile
        if getattr(auth, 'preferences', None) is not None:
            auth.preferences.risk_profile = evaluation.risk_profile

        await db.commit()

    return AcademyInvestorProfileAssessmentResponse(
        answers=payload,
        score=evaluation.score,
        max_score=evaluation.max_score,
        risk_profile=evaluation.risk_profile,
        risk_profile_label=evaluation.risk_profile_label,
        investment_style=evaluation.investment_style,
        investment_style_label=evaluation.investment_style_label,
        style_hint=evaluation.style_hint,
        recommendations=[
            AcademyInvestorProfileRecommendationResponse(slug=item.slug, title=item.title, reason=item.reason)
            for item in evaluation.recommendations
        ],
        completed_at=completed_at,
        saved=saved,
    )


@learner_router.get("/courses/{course_slug}", response_model=AcademyCourseDetailResponse)
async def get_academy_course(
    request: Request,
    course_slug: str,
    auth: AuthenticatedUser = Depends(require_endpoint_access("academy.course_detail")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyCourseDetailResponse:
    enforce_rate_limit(request, scope="academy_course", limit=180, window_seconds=60)
    await _ensure_academy_seeded(db)
    legacy_user_key = _legacy_user_key_for_auth(auth) or DEFAULT_USER_KEY
    state = await _load_state(db, user_profile_id=auth.profile.id, legacy_user_key=legacy_user_key)

    course = state.course_by_slug.get(course_slug)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "academy_course_not_found"})

    track = state.track_by_id[course.track_id]
    lessons = state.lessons_by_course_id.get(course.id, [])
    track_response = _build_track_response(
        track,
        [
            _build_course_card(
                item,
                track,
                state.lessons_by_course_id.get(item.id, []),
                state.course_progress_by_course_id.get(item.id),
                state.lesson_progress_by_lesson_id,
                state.resources_by_lesson_id,
            )
            for item in state.courses_by_track_id.get(track.id, [])
        ],
    )
    course_card = _build_course_card(
        course,
        track,
        lessons,
        state.course_progress_by_course_id.get(course.id),
        state.lesson_progress_by_lesson_id,
        state.resources_by_lesson_id,
    )
    lesson_summaries = [
        _build_lesson_summary(
            lesson,
            state.resources_by_lesson_id.get(lesson.id, []),
            state.lesson_progress_by_lesson_id.get(lesson.id),
        )
        for lesson in lessons
    ]

    return AcademyCourseDetailResponse(
        user_key=legacy_user_key,
        track=track_response,
        course=course_card,
        progress=_build_course_progress_response(state.course_progress_by_course_id.get(course.id)),
        lessons=lesson_summaries,
        first_lesson_slug=lesson_summaries[0].slug if lesson_summaries else None,
        next_lesson_slug=course_card.next_lesson_slug,
    )


@learner_router.get("/courses/{course_slug}/lessons/{lesson_slug}", response_model=AcademyLessonDetailResponse)
async def get_academy_lesson(
    request: Request,
    course_slug: str,
    lesson_slug: str,
    auth: AuthenticatedUser = Depends(require_endpoint_access("academy.lesson_detail")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyLessonDetailResponse:
    enforce_rate_limit(request, scope="academy_lesson", limit=240, window_seconds=60)
    await _ensure_academy_seeded(db)
    legacy_user_key = _legacy_user_key_for_auth(auth) or DEFAULT_USER_KEY
    state = await _load_state(db, user_profile_id=auth.profile.id, legacy_user_key=legacy_user_key)

    course = state.course_by_slug.get(course_slug)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "academy_course_not_found"})

    lesson = state.lesson_by_slug.get((course.id, lesson_slug))
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": "academy_lesson_not_found"})

    track = state.track_by_id[course.track_id]
    lessons = state.lessons_by_course_id.get(course.id, [])
    lesson_index = next((index for index, item in enumerate(lessons) if item.id == lesson.id), None)
    previous_lesson_slug = lessons[lesson_index - 1].slug if lesson_index is not None and lesson_index > 0 else None
    next_lesson_slug = lessons[lesson_index + 1].slug if lesson_index is not None and lesson_index + 1 < len(lessons) else None

    track_response = _build_track_response(
        track,
        [
            _build_course_card(
                item,
                track,
                state.lessons_by_course_id.get(item.id, []),
                state.course_progress_by_course_id.get(item.id),
                state.lesson_progress_by_lesson_id,
                state.resources_by_lesson_id,
            )
            for item in state.courses_by_track_id.get(track.id, [])
        ],
    )
    course_card = _build_course_card(
        course,
        track,
        lessons,
        state.course_progress_by_course_id.get(course.id),
        state.lesson_progress_by_lesson_id,
        state.resources_by_lesson_id,
    )
    navigation = [
        _build_lesson_summary(
            item,
            state.resources_by_lesson_id.get(item.id, []),
            state.lesson_progress_by_lesson_id.get(item.id),
        )
        for item in lessons
    ]
    lesson_progress = state.lesson_progress_by_lesson_id.get(lesson.id)

    return AcademyLessonDetailResponse(
        user_key=legacy_user_key,
        track=track_response,
        course=course_card,
        course_progress=_build_course_progress_response(state.course_progress_by_course_id.get(course.id)),
        lesson=_build_lesson_summary(lesson, state.resources_by_lesson_id.get(lesson.id, []), lesson_progress),
        lesson_progress=_build_lesson_progress_response(lesson_progress),
        content_markdown=lesson.content_markdown,
        resources=[_build_resource_response(resource) for resource in state.resources_by_lesson_id.get(lesson.id, [])],
        lesson_navigation=navigation,
        previous_lesson_slug=previous_lesson_slug,
        next_lesson_slug=next_lesson_slug,
    )


@learner_router.post("/progress/lessons/{lesson_id}", response_model=AcademyProgressMutationResponse)
async def update_lesson_progress(
    request: Request,
    lesson_id: str,
    payload: AcademyLessonProgressUpdateRequest,
    auth: AuthenticatedUser = Depends(require_endpoint_access("academy.lesson_progress")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyProgressMutationResponse:
    enforce_rate_limit(request, scope="academy_lesson_progress", limit=240, window_seconds=60)
    await _ensure_academy_seeded(db)
    legacy_user_key = _legacy_user_key_for_auth(auth) or DEFAULT_USER_KEY
    lesson = await _get_lesson_or_404(db, lesson_id)

    progress = await _resolve_lesson_progress_row(
        db,
        user_profile_id=auth.profile.id,
        legacy_user_key=legacy_user_key,
        lesson_id=lesson.id,
    )
    if progress is None:
        progress = UserTrainingLessonProgress(
            user_key=legacy_user_key,
            user_profile_id=auth.profile.id,
            lesson_id=lesson.id,
        )
        db.add(progress)

    status_value, completion_value = _progress_status(payload.status, payload.completion_percent)
    now = datetime.now(timezone.utc)
    was_started = progress.started_at is not None
    progress.status = status_value
    progress.completion_percent = completion_value

    if payload.last_position_seconds is not None:
        progress.last_position_seconds = payload.last_position_seconds
    if payload.last_page is not None:
        progress.last_page = payload.last_page
    if not was_started and status_value != "not_started":
        progress.started_at = now
    if status_value == "completed":
        progress.completed_at = now
    elif status_value != "completed":
        progress.completed_at = None

    course = await _get_course_or_404(db, lesson.course_id)
    await db.flush()
    course_progress = await _recalculate_course_progress(
        db,
        user_profile_id=auth.profile.id,
        legacy_user_key=legacy_user_key,
        course=course,
    )
    await db.commit()

    return AcademyProgressMutationResponse(
        user_key=legacy_user_key,
        lesson_progress=_build_lesson_progress_response(progress),
        course_progress=_build_course_progress_response(course_progress),
    )


@learner_router.post("/progress/courses/{course_id}", response_model=AcademyProgressMutationResponse)
async def update_course_progress(
    request: Request,
    course_id: str,
    payload: AcademyCourseProgressUpdateRequest,
    auth: AuthenticatedUser = Depends(require_endpoint_access("academy.course_progress")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyProgressMutationResponse:
    enforce_rate_limit(request, scope="academy_course_progress", limit=240, window_seconds=60)
    await _ensure_academy_seeded(db)
    legacy_user_key = _legacy_user_key_for_auth(auth) or DEFAULT_USER_KEY
    course = await _get_course_or_404(db, course_id)

    progress = await _resolve_course_progress_row(
        db,
        user_profile_id=auth.profile.id,
        legacy_user_key=legacy_user_key,
        course_id=course.id,
    )
    if progress is None:
        progress = UserTrainingCourseProgress(
            user_key=legacy_user_key,
            user_profile_id=auth.profile.id,
            course_id=course.id,
        )
        db.add(progress)

    status_value, completion_value = _progress_status(payload.status, payload.completion_percent)
    now = datetime.now(timezone.utc)
    if progress.started_at is None and status_value != "not_started":
        progress.started_at = now
    progress.status = status_value
    progress.completion_percent = completion_value
    if payload.last_lesson_id is not None:
        progress.last_lesson_id = payload.last_lesson_id
    if status_value == "completed":
        progress.completed_at = now
    elif status_value != "completed":
        progress.completed_at = None

    await db.commit()
    return AcademyProgressMutationResponse(
        user_key=legacy_user_key,
        course_progress=_build_course_progress_response(progress),
    )


@admin_router.get("", response_model=AcademyAdminOverviewResponse)
async def get_academy_admin_overview(
    request: Request,
    _admin: AuthenticatedUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyAdminOverviewResponse:
    enforce_rate_limit(request, scope="academy_admin_overview", limit=120, window_seconds=60)
    await _ensure_academy_seeded(db)
    return await _build_admin_overview(db)


@admin_router.post("/seed", response_model=AcademyAdminOverviewResponse)
async def seed_academy_admin(
    request: Request,
    _admin: AuthenticatedUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyAdminOverviewResponse:
    enforce_rate_limit(request, scope="academy_admin_seed", limit=30, window_seconds=60)
    await _ensure_academy_seeded(db)
    return await _build_admin_overview(db)


@admin_router.post("/tracks", response_model=AcademyAdminTrackResponse)
async def create_academy_track(
    request: Request,
    payload: AcademyAdminTrackCreateRequest,
    _admin: AuthenticatedUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyAdminTrackResponse:
    enforce_rate_limit(request, scope="academy_admin_track_create", limit=120, window_seconds=60)
    track = TrainingTrack(
        id=str(uuid.uuid4()),
        slug=_normalize_slug(payload.slug),
        title=payload.title,
        description=payload.description,
        level=payload.level,
        callout=payload.callout,
        order_index=payload.order_index,
        is_published=payload.is_published,
    )
    db.add(track)
    await db.commit()
    overview = await _build_admin_overview(db)
    return _find_admin_track(overview, track.id)


@admin_router.patch("/tracks/{track_id}", response_model=AcademyAdminTrackResponse)
async def update_academy_track(
    request: Request,
    track_id: str,
    payload: AcademyAdminTrackUpdateRequest,
    _admin: AuthenticatedUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyAdminTrackResponse:
    enforce_rate_limit(request, scope="academy_admin_track_update", limit=120, window_seconds=60)
    track = await _get_track_or_404(db, track_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        if key == "slug" and value is not None:
            value = _normalize_slug(value)
        setattr(track, key, value)
    await db.commit()
    overview = await _build_admin_overview(db)
    return _find_admin_track(overview, track.id)


@admin_router.delete("/tracks/{track_id}", response_model=APIMessage)
async def delete_academy_track(
    request: Request,
    track_id: str,
    _admin: AuthenticatedUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> APIMessage:
    enforce_rate_limit(request, scope="academy_admin_track_delete", limit=120, window_seconds=60)
    track = await _get_track_or_404(db, track_id)
    await db.delete(track)
    await db.commit()
    return APIMessage(message="academy_track_deleted")


@admin_router.post("/courses", response_model=AcademyAdminCourseResponse)
async def create_academy_course(
    request: Request,
    payload: AcademyAdminCourseCreateRequest,
    _admin: AuthenticatedUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyAdminCourseResponse:
    enforce_rate_limit(request, scope="academy_admin_course_create", limit=120, window_seconds=60)
    await _get_track_or_404(db, payload.track_id)
    course = TrainingCourse(
        id=str(uuid.uuid4()),
        track_id=payload.track_id,
        slug=_normalize_slug(payload.slug),
        title=payload.title,
        description=payload.description,
        overview=payload.overview,
        cover_image_url=payload.cover_image_url,
        estimated_duration_minutes=payload.estimated_duration_minutes,
        order_index=payload.order_index,
        is_published=payload.is_published,
    )
    db.add(course)
    await db.commit()
    overview = await _build_admin_overview(db)
    return _find_admin_course(overview, course.id)


@admin_router.patch("/courses/{course_id}", response_model=AcademyAdminCourseResponse)
async def update_academy_course(
    request: Request,
    course_id: str,
    payload: AcademyAdminCourseUpdateRequest,
    _admin: AuthenticatedUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyAdminCourseResponse:
    enforce_rate_limit(request, scope="academy_admin_course_update", limit=120, window_seconds=60)
    course = await _get_course_or_404(db, course_id)
    changes = payload.model_dump(exclude_unset=True)
    if "track_id" in changes and changes["track_id"] is not None:
        await _get_track_or_404(db, changes["track_id"])
    for key, value in changes.items():
        if key == "slug" and value is not None:
            value = _normalize_slug(value)
        setattr(course, key, value)
    await db.commit()
    overview = await _build_admin_overview(db)
    return _find_admin_course(overview, course.id)


@admin_router.delete("/courses/{course_id}", response_model=APIMessage)
async def delete_academy_course(
    request: Request,
    course_id: str,
    _admin: AuthenticatedUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> APIMessage:
    enforce_rate_limit(request, scope="academy_admin_course_delete", limit=120, window_seconds=60)
    course = await _get_course_or_404(db, course_id)
    await db.delete(course)
    await db.commit()
    return APIMessage(message="academy_course_deleted")


@admin_router.post("/lessons", response_model=AcademyAdminLessonResponse)
async def create_academy_lesson(
    request: Request,
    payload: AcademyAdminLessonCreateRequest,
    _admin: AuthenticatedUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyAdminLessonResponse:
    enforce_rate_limit(request, scope="academy_admin_lesson_create", limit=120, window_seconds=60)
    await _get_course_or_404(db, payload.course_id)
    lesson = TrainingLesson(
        id=str(uuid.uuid4()),
        course_id=payload.course_id,
        slug=_normalize_slug(payload.slug),
        title=payload.title,
        summary=payload.summary,
        content_markdown=payload.content_markdown,
        estimated_duration_minutes=payload.estimated_duration_minutes,
        order_index=payload.order_index,
        is_published=payload.is_published,
    )
    db.add(lesson)
    await db.commit()
    overview = await _build_admin_overview(db)
    return _find_admin_lesson(overview, lesson.id)


@admin_router.patch("/lessons/{lesson_id}", response_model=AcademyAdminLessonResponse)
async def update_academy_lesson(
    request: Request,
    lesson_id: str,
    payload: AcademyAdminLessonUpdateRequest,
    _admin: AuthenticatedUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyAdminLessonResponse:
    enforce_rate_limit(request, scope="academy_admin_lesson_update", limit=120, window_seconds=60)
    lesson = await _get_lesson_or_404(db, lesson_id)
    changes = payload.model_dump(exclude_unset=True)
    if "course_id" in changes and changes["course_id"] is not None:
        await _get_course_or_404(db, changes["course_id"])
    for key, value in changes.items():
        if key == "slug" and value is not None:
            value = _normalize_slug(value)
        setattr(lesson, key, value)
    await db.commit()
    overview = await _build_admin_overview(db)
    return _find_admin_lesson(overview, lesson.id)


@admin_router.delete("/lessons/{lesson_id}", response_model=APIMessage)
async def delete_academy_lesson(
    request: Request,
    lesson_id: str,
    _admin: AuthenticatedUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> APIMessage:
    enforce_rate_limit(request, scope="academy_admin_lesson_delete", limit=120, window_seconds=60)
    lesson = await _get_lesson_or_404(db, lesson_id)
    await db.delete(lesson)
    await db.commit()
    return APIMessage(message="academy_lesson_deleted")


@admin_router.post("/resources", response_model=AcademyAdminResourceResponse)
async def create_academy_resource(
    request: Request,
    payload: AcademyAdminResourceCreateRequest,
    _admin: AuthenticatedUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyAdminResourceResponse:
    enforce_rate_limit(request, scope="academy_admin_resource_create", limit=120, window_seconds=60)
    await _get_lesson_or_404(db, payload.lesson_id)
    resource = TrainingResource(
        id=str(uuid.uuid4()),
        lesson_id=payload.lesson_id,
        resource_type=payload.resource_type,
        title=payload.title,
        description=payload.description,
        url=payload.url,
        mime_type=payload.mime_type,
        duration_seconds=payload.duration_seconds,
        order_index=payload.order_index,
        is_downloadable=payload.is_downloadable,
        is_published=payload.is_published,
    )
    db.add(resource)
    await db.commit()
    overview = await _build_admin_overview(db)
    return _find_admin_resource(overview, resource.id)


@admin_router.patch("/resources/{resource_id}", response_model=AcademyAdminResourceResponse)
async def update_academy_resource(
    request: Request,
    resource_id: str,
    payload: AcademyAdminResourceUpdateRequest,
    _admin: AuthenticatedUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> AcademyAdminResourceResponse:
    enforce_rate_limit(request, scope="academy_admin_resource_update", limit=120, window_seconds=60)
    resource = await _get_resource_or_404(db, resource_id)
    changes = payload.model_dump(exclude_unset=True)
    if "lesson_id" in changes and changes["lesson_id"] is not None:
        await _get_lesson_or_404(db, changes["lesson_id"])
    for key, value in changes.items():
        setattr(resource, key, value)
    await db.commit()
    overview = await _build_admin_overview(db)
    return _find_admin_resource(overview, resource.id)


@admin_router.delete("/resources/{resource_id}", response_model=APIMessage)
async def delete_academy_resource(
    request: Request,
    resource_id: str,
    _admin: AuthenticatedUser = Depends(require_role("admin")),
    db: AsyncSession = Depends(get_db_session),
) -> APIMessage:
    enforce_rate_limit(request, scope="academy_admin_resource_delete", limit=120, window_seconds=60)
    resource = await _get_resource_or_404(db, resource_id)
    await db.delete(resource)
    await db.commit()
    return APIMessage(message="academy_resource_deleted")
