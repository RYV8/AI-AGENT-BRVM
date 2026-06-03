"""Add training academy schema."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0007_training_academy_schema"
down_revision = "0006_foundational_data_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "training_tracks",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("slug", sa.String(length=160), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("level", sa.String(length=64), nullable=False),
        sa.Column("callout", sa.Text(), nullable=True),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id", name="pk_training_tracks"),
        sa.UniqueConstraint("slug", name="uq_training_tracks_slug"),
    )
    op.create_index("ix_training_tracks_order", "training_tracks", ["order_index"])

    op.create_table(
        "training_courses",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("track_id", sa.String(length=36), nullable=False),
        sa.Column("slug", sa.String(length=160), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("overview", sa.Text(), nullable=False),
        sa.Column("cover_image_url", sa.Text(), nullable=True),
        sa.Column("estimated_duration_minutes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["track_id"], ["training_tracks.id"], name="fk_training_courses_track_id_training_tracks", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_training_courses"),
        sa.UniqueConstraint("slug", name="uq_training_courses_slug"),
    )
    op.create_index("ix_training_courses_track_order", "training_courses", ["track_id", "order_index"])

    op.create_table(
        "training_lessons",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("course_id", sa.String(length=36), nullable=False),
        sa.Column("slug", sa.String(length=160), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("content_markdown", sa.Text(), nullable=False),
        sa.Column("estimated_duration_minutes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["course_id"], ["training_courses.id"], name="fk_training_lessons_course_id_training_courses", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_training_lessons"),
        sa.UniqueConstraint("course_id", "slug", name="uq_training_lessons_course_slug"),
    )
    op.create_index("ix_training_lessons_course_order", "training_lessons", ["course_id", "order_index"])

    op.create_table(
        "training_resources",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("lesson_id", sa.String(length=36), nullable=False),
        sa.Column("resource_type", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("mime_type", sa.String(length=255), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_downloadable", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["lesson_id"], ["training_lessons.id"], name="fk_training_resources_lesson_id_training_lessons", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_training_resources"),
    )
    op.create_index("ix_training_resources_lesson_order", "training_resources", ["lesson_id", "order_index"])

    op.create_table(
        "user_training_course_progress",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_key", sa.String(length=160), nullable=False),
        sa.Column("course_id", sa.String(length=36), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="not_started"),
        sa.Column("completion_percent", sa.Float(), nullable=False, server_default="0"),
        sa.Column("last_lesson_id", sa.String(length=36), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["course_id"], ["training_courses.id"], name="fk_training_course_progress_course_id_training_courses", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["last_lesson_id"], ["training_lessons.id"], name="fk_training_course_progress_last_lesson_id_training_lessons", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_user_training_course_progress"),
        sa.UniqueConstraint("user_key", "course_id", name="uq_training_course_progress_user_course"),
    )
    op.create_index("ix_training_course_progress_user_updated", "user_training_course_progress", ["user_key", "updated_at"])

    op.create_table(
        "user_training_lesson_progress",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_key", sa.String(length=160), nullable=False),
        sa.Column("lesson_id", sa.String(length=36), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="not_started"),
        sa.Column("completion_percent", sa.Float(), nullable=False, server_default="0"),
        sa.Column("last_position_seconds", sa.Integer(), nullable=True),
        sa.Column("last_page", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["lesson_id"], ["training_lessons.id"], name="fk_training_lesson_progress_lesson_id_training_lessons", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_user_training_lesson_progress"),
        sa.UniqueConstraint("user_key", "lesson_id", name="uq_training_lesson_progress_user_lesson"),
    )
    op.create_index("ix_training_lesson_progress_user_updated", "user_training_lesson_progress", ["user_key", "updated_at"])


def downgrade() -> None:
    op.drop_index("ix_training_lesson_progress_user_updated", table_name="user_training_lesson_progress")
    op.drop_table("user_training_lesson_progress")

    op.drop_index("ix_training_course_progress_user_updated", table_name="user_training_course_progress")
    op.drop_table("user_training_course_progress")

    op.drop_index("ix_training_resources_lesson_order", table_name="training_resources")
    op.drop_table("training_resources")

    op.drop_index("ix_training_lessons_course_order", table_name="training_lessons")
    op.drop_table("training_lessons")

    op.drop_index("ix_training_courses_track_order", table_name="training_courses")
    op.drop_table("training_courses")

    op.drop_index("ix_training_tracks_order", table_name="training_tracks")
    op.drop_table("training_tracks")
