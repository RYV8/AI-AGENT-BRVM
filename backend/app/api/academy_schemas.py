from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


InvestorProfileHorizon = Literal["moins_2", "de_2_a_5", "de_5_a_8", "plus_8"]
InvestorProfileReaction = Literal["vendre", "attendre", "renforcer", "acheter_plus"]
InvestorProfileObjective = Literal["dividendes", "equilibre", "croissance", "opportunites"]
InvestorProfileBudgetShare = Literal["moins_10", "de_10_a_20", "de_20_a_35", "plus_35"]
InvestorProfileLiquidity = Literal["evite", "petite_ligne", "attends", "pas_bloquant"]
InvestorProfileStyle = Literal["revenu_regulier", "bonne_affaire", "croissance", "occasion_tactique"]


class AcademyInvestorProfileAnswers(BaseModel):
    horizon: InvestorProfileHorizon
    reaction: InvestorProfileReaction
    objective: InvestorProfileObjective
    budget_share: InvestorProfileBudgetShare
    liquidity: InvestorProfileLiquidity
    style: InvestorProfileStyle


class AcademyInvestorProfileRecommendationResponse(BaseModel):
    slug: str
    title: str
    reason: str


class AcademyInvestorProfileAssessmentResponse(BaseModel):
    answers: AcademyInvestorProfileAnswers
    score: int
    max_score: int
    risk_profile: str
    risk_profile_label: str
    investment_style: str
    investment_style_label: str
    style_hint: str
    recommendations: list[AcademyInvestorProfileRecommendationResponse] = Field(default_factory=list)
    completed_at: datetime
    saved: bool = True


class AcademyInvestorProfileAssessmentStateResponse(BaseModel):
    latest_assessment: AcademyInvestorProfileAssessmentResponse | None = None


class AcademyLessonProgressResponse(BaseModel):
    lesson_id: str
    status: str
    completion_percent: float
    last_position_seconds: int | None = None
    last_page: int | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class AcademyCourseProgressResponse(BaseModel):
    course_id: str
    status: str
    completion_percent: float
    started_at: datetime | None = None
    completed_at: datetime | None = None
    last_lesson_id: str | None = None


class AcademyResourceResponse(BaseModel):
    id: str
    lesson_id: str
    resource_type: str
    title: str
    description: str | None = None
    url: str
    mime_type: str | None = None
    duration_seconds: int | None = None
    order_index: int
    is_downloadable: bool
    is_validation_resource: bool = False


class AcademyLessonSummaryResponse(BaseModel):
    id: str
    slug: str
    title: str
    summary: str
    estimated_duration_minutes: int
    order_index: int
    resource_count: int
    resources: list[AcademyResourceResponse] = Field(default_factory=list)
    progress: AcademyLessonProgressResponse | None = None


class AcademyCourseCardResponse(BaseModel):
    id: str
    track_id: str
    track_slug: str
    track_title: str
    slug: str
    title: str
    description: str
    overview: str
    cover_image_url: str | None = None
    estimated_duration_minutes: int
    order_index: int
    lesson_count: int
    completed_lesson_count: int
    validation_resource_count: int = 0
    progress_percent: float
    status: str
    next_lesson_slug: str | None = None


class AcademyTrackResponse(BaseModel):
    id: str
    slug: str
    title: str
    description: str
    level: str
    callout: str | None = None
    order_index: int
    course_count: int
    total_duration_minutes: int
    courses: list[AcademyCourseCardResponse] = Field(default_factory=list)


class AcademyTrackListResponse(BaseModel):
    user_key: str
    tracks: list[AcademyTrackResponse] = Field(default_factory=list)


class AcademyContinueLearningResponse(BaseModel):
    course_slug: str
    course_title: str
    lesson_slug: str
    lesson_title: str
    track_title: str
    progress_percent: float


class AcademyDashboardSummaryResponse(BaseModel):
    courses_started: int
    courses_completed: int
    lessons_completed: int
    global_progress_percent: float


class AcademyDashboardResponse(BaseModel):
    user_key: str
    summary: AcademyDashboardSummaryResponse
    continue_learning: AcademyContinueLearningResponse | None = None
    tracks: list[AcademyTrackResponse] = Field(default_factory=list)


class AcademyCourseDetailResponse(BaseModel):
    user_key: str
    track: AcademyTrackResponse
    course: AcademyCourseCardResponse
    progress: AcademyCourseProgressResponse | None = None
    lessons: list[AcademyLessonSummaryResponse] = Field(default_factory=list)
    first_lesson_slug: str | None = None
    next_lesson_slug: str | None = None


class AcademyLessonDetailResponse(BaseModel):
    user_key: str
    track: AcademyTrackResponse
    course: AcademyCourseCardResponse
    course_progress: AcademyCourseProgressResponse | None = None
    lesson: AcademyLessonSummaryResponse
    lesson_progress: AcademyLessonProgressResponse | None = None
    content_markdown: str
    resources: list[AcademyResourceResponse] = Field(default_factory=list)
    lesson_navigation: list[AcademyLessonSummaryResponse] = Field(default_factory=list)
    previous_lesson_slug: str | None = None
    next_lesson_slug: str | None = None


class AcademyLessonProgressUpdateRequest(BaseModel):
    status: str | None = Field(default=None, max_length=24)
    completion_percent: float | None = Field(default=None, ge=0, le=100)
    last_position_seconds: int | None = Field(default=None, ge=0)
    last_page: int | None = Field(default=None, ge=0)


class AcademyCourseProgressUpdateRequest(BaseModel):
    status: str | None = Field(default=None, max_length=24)
    completion_percent: float | None = Field(default=None, ge=0, le=100)
    last_lesson_id: str | None = Field(default=None, max_length=36)


class AcademyProgressMutationResponse(BaseModel):
    user_key: str
    lesson_progress: AcademyLessonProgressResponse | None = None
    course_progress: AcademyCourseProgressResponse | None = None


class AcademyAdminResourceResponse(BaseModel):
    id: str
    lesson_id: str
    resource_type: str
    title: str
    description: str | None = None
    url: str
    mime_type: str | None = None
    duration_seconds: int | None = None
    order_index: int
    is_downloadable: bool
    is_published: bool
    is_validation_resource: bool = False


class AcademyAdminLessonResponse(BaseModel):
    id: str
    course_id: str
    slug: str
    title: str
    summary: str
    content_markdown: str
    estimated_duration_minutes: int
    order_index: int
    is_published: bool
    resources: list[AcademyAdminResourceResponse] = Field(default_factory=list)


class AcademyAdminCourseResponse(BaseModel):
    id: str
    track_id: str
    track_title: str
    slug: str
    title: str
    description: str
    overview: str
    cover_image_url: str | None = None
    estimated_duration_minutes: int
    order_index: int
    is_published: bool
    lessons: list[AcademyAdminLessonResponse] = Field(default_factory=list)


class AcademyAdminTrackResponse(BaseModel):
    id: str
    slug: str
    title: str
    description: str
    level: str
    callout: str | None = None
    order_index: int
    is_published: bool
    courses: list[AcademyAdminCourseResponse] = Field(default_factory=list)


class AcademyAdminOverviewResponse(BaseModel):
    tracks: list[AcademyAdminTrackResponse] = Field(default_factory=list)


class AcademyAdminTrackCreateRequest(BaseModel):
    slug: str = Field(min_length=2, max_length=160)
    title: str = Field(min_length=2, max_length=255)
    description: str = Field(min_length=10)
    level: str = Field(min_length=2, max_length=64)
    callout: str | None = None
    order_index: int = 0
    is_published: bool = True


class AcademyAdminTrackUpdateRequest(BaseModel):
    slug: str | None = Field(default=None, min_length=2, max_length=160)
    title: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = Field(default=None, min_length=10)
    level: str | None = Field(default=None, min_length=2, max_length=64)
    callout: str | None = None
    order_index: int | None = None
    is_published: bool | None = None


class AcademyAdminCourseCreateRequest(BaseModel):
    track_id: str = Field(min_length=36, max_length=36)
    slug: str = Field(min_length=2, max_length=160)
    title: str = Field(min_length=2, max_length=255)
    description: str = Field(min_length=10)
    overview: str = Field(min_length=10)
    cover_image_url: str | None = None
    estimated_duration_minutes: int = Field(default=0, ge=0)
    order_index: int = 0
    is_published: bool = True


class AcademyAdminCourseUpdateRequest(BaseModel):
    track_id: str | None = Field(default=None, min_length=36, max_length=36)
    slug: str | None = Field(default=None, min_length=2, max_length=160)
    title: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = Field(default=None, min_length=10)
    overview: str | None = Field(default=None, min_length=10)
    cover_image_url: str | None = None
    estimated_duration_minutes: int | None = Field(default=None, ge=0)
    order_index: int | None = None
    is_published: bool | None = None


class AcademyAdminLessonCreateRequest(BaseModel):
    course_id: str = Field(min_length=36, max_length=36)
    slug: str = Field(min_length=2, max_length=160)
    title: str = Field(min_length=2, max_length=255)
    summary: str = Field(min_length=10)
    content_markdown: str = Field(min_length=10)
    estimated_duration_minutes: int = Field(default=0, ge=0)
    order_index: int = 0
    is_published: bool = True


class AcademyAdminLessonUpdateRequest(BaseModel):
    course_id: str | None = Field(default=None, min_length=36, max_length=36)
    slug: str | None = Field(default=None, min_length=2, max_length=160)
    title: str | None = Field(default=None, min_length=2, max_length=255)
    summary: str | None = Field(default=None, min_length=10)
    content_markdown: str | None = Field(default=None, min_length=10)
    estimated_duration_minutes: int | None = Field(default=None, ge=0)
    order_index: int | None = None
    is_published: bool | None = None


class AcademyAdminResourceCreateRequest(BaseModel):
    lesson_id: str = Field(min_length=36, max_length=36)
    resource_type: str = Field(min_length=2, max_length=32)
    title: str = Field(min_length=2, max_length=255)
    description: str | None = None
    url: str = Field(min_length=8)
    mime_type: str | None = None
    duration_seconds: int | None = Field(default=None, ge=0)
    order_index: int = 0
    is_downloadable: bool = False
    is_published: bool = True


class AcademyAdminResourceUpdateRequest(BaseModel):
    lesson_id: str | None = Field(default=None, min_length=36, max_length=36)
    resource_type: str | None = Field(default=None, min_length=2, max_length=32)
    title: str | None = Field(default=None, min_length=2, max_length=255)
    description: str | None = None
    url: str | None = Field(default=None, min_length=8)
    mime_type: str | None = None
    duration_seconds: int | None = Field(default=None, ge=0)
    order_index: int | None = None
    is_downloadable: bool | None = None
    is_published: bool | None = None
