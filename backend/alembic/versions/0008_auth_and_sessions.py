"""Add auth, session, preferences and academy profile linkage."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0008_auth_and_sessions"
down_revision = "0007_training_academy_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "user_profiles",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("supabase_user_id", sa.String(length=128), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=True),
        sa.Column("avatar_url", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id", name="pk_user_profiles"),
        sa.UniqueConstraint("supabase_user_id", name="uq_user_profiles_supabase_user_id"),
        sa.UniqueConstraint("email", name="uq_user_profiles_email"),
    )

    op.create_table(
        "user_roles",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_profile_id", sa.String(length=36), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("assigned_reason", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["user_profile_id"], ["user_profiles.id"], name="fk_user_roles_user_profile_id_user_profiles", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_user_roles"),
        sa.UniqueConstraint("user_profile_id", "role", name="uq_user_roles_profile_role"),
    )
    op.create_index("ix_user_roles_role", "user_roles", ["role"])

    op.create_table(
        "plan_subscriptions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_profile_id", sa.String(length=36), nullable=False),
        sa.Column("plan_code", sa.String(length=32), nullable=False, server_default="standard"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("provider", sa.String(length=64), nullable=True),
        sa.Column("external_reference", sa.String(length=128), nullable=True),
        sa.Column("quota_json", sa.JSON(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["user_profile_id"], ["user_profiles.id"], name="fk_plan_subscriptions_user_profile_id_user_profiles", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_plan_subscriptions"),
    )
    op.create_index("ix_plan_subscriptions_profile_status", "plan_subscriptions", ["user_profile_id", "status"])

    op.create_table(
        "app_sessions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_profile_id", sa.String(length=36), nullable=False),
        sa.Column("session_token_hash", sa.String(length=64), nullable=False),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["user_profile_id"], ["user_profiles.id"], name="fk_app_sessions_user_profile_id_user_profiles", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_app_sessions"),
        sa.UniqueConstraint("session_token_hash", name="uq_app_sessions_token_hash"),
    )
    op.create_index("ix_app_sessions_profile_expires", "app_sessions", ["user_profile_id", "expires_at"])

    op.create_table(
        "user_preferences",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_profile_id", sa.String(length=36), nullable=False),
        sa.Column("risk_profile", sa.String(length=32), nullable=False, server_default="equilibre"),
        sa.Column("whatsapp_number", sa.String(length=32), nullable=True),
        sa.Column("whatsapp_confirmed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("auto_send", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("audio_duration", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("video_duration", sa.Integer(), nullable=False, server_default="90"),
        sa.Column("level", sa.String(length=32), nullable=False, server_default="intermediaire"),
        sa.Column("style", sa.String(length=32), nullable=False, server_default="concis"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["user_profile_id"], ["user_profiles.id"], name="fk_user_preferences_user_profile_id_user_profiles", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_user_preferences"),
        sa.UniqueConstraint("user_profile_id", name="uq_user_preferences_profile"),
    )

    op.create_table(
        "auth_audit_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_profile_id", sa.String(length=36), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("event_status", sa.String(length=32), nullable=False, server_default="success"),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["user_profile_id"], ["user_profiles.id"], name="fk_auth_audit_events_user_profile_id_user_profiles", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_auth_audit_events"),
    )
    op.create_index("ix_auth_audit_events_profile_created", "auth_audit_events", ["user_profile_id", "created_at"])

    op.add_column("analysis_runs", sa.Column("requested_by_profile_id", sa.String(length=36), nullable=True))
    op.create_foreign_key(
        "fk_analysis_runs_requested_by_profile_id_user_profiles",
        "analysis_runs",
        "user_profiles",
        ["requested_by_profile_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_analysis_runs_profile_started", "analysis_runs", ["requested_by_profile_id", "started_at"])

    op.add_column("user_training_course_progress", sa.Column("user_profile_id", sa.String(length=36), nullable=True))
    op.create_foreign_key(
        "fk_training_course_progress_user_profile_id_user_profiles",
        "user_training_course_progress",
        "user_profiles",
        ["user_profile_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_unique_constraint(
        "uq_training_course_progress_profile_course",
        "user_training_course_progress",
        ["user_profile_id", "course_id"],
    )
    op.create_index(
        "ix_training_course_progress_profile_updated",
        "user_training_course_progress",
        ["user_profile_id", "updated_at"],
    )

    op.add_column("user_training_lesson_progress", sa.Column("user_profile_id", sa.String(length=36), nullable=True))
    op.create_foreign_key(
        "fk_training_lesson_progress_user_profile_id_user_profiles",
        "user_training_lesson_progress",
        "user_profiles",
        ["user_profile_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_unique_constraint(
        "uq_training_lesson_progress_profile_lesson",
        "user_training_lesson_progress",
        ["user_profile_id", "lesson_id"],
    )
    op.create_index(
        "ix_training_lesson_progress_profile_updated",
        "user_training_lesson_progress",
        ["user_profile_id", "updated_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_training_lesson_progress_profile_updated", table_name="user_training_lesson_progress")
    op.drop_constraint("uq_training_lesson_progress_profile_lesson", "user_training_lesson_progress", type_="unique")
    op.drop_constraint("fk_training_lesson_progress_user_profile_id_user_profiles", "user_training_lesson_progress", type_="foreignkey")
    op.drop_column("user_training_lesson_progress", "user_profile_id")

    op.drop_index("ix_training_course_progress_profile_updated", table_name="user_training_course_progress")
    op.drop_constraint("uq_training_course_progress_profile_course", "user_training_course_progress", type_="unique")
    op.drop_constraint("fk_training_course_progress_user_profile_id_user_profiles", "user_training_course_progress", type_="foreignkey")
    op.drop_column("user_training_course_progress", "user_profile_id")

    op.drop_index("ix_analysis_runs_profile_started", table_name="analysis_runs")
    op.drop_constraint("fk_analysis_runs_requested_by_profile_id_user_profiles", "analysis_runs", type_="foreignkey")
    op.drop_column("analysis_runs", "requested_by_profile_id")

    op.drop_index("ix_auth_audit_events_profile_created", table_name="auth_audit_events")
    op.drop_table("auth_audit_events")

    op.drop_table("user_preferences")

    op.drop_index("ix_app_sessions_profile_expires", table_name="app_sessions")
    op.drop_table("app_sessions")

    op.drop_index("ix_plan_subscriptions_profile_status", table_name="plan_subscriptions")
    op.drop_table("plan_subscriptions")

    op.drop_index("ix_user_roles_role", table_name="user_roles")
    op.drop_table("user_roles")

    op.drop_table("user_profiles")
