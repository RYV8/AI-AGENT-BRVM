"""Add billing checkout sessions and billing webhook events."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0010_billing_checkout_and_webhooks"
down_revision = "0009_whatsapp_service_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Alembic's version table was created with a short varchar length in an older migration.
    # This revision ID exceeds that limit, so widen the column before Alembic writes the new head.
    op.alter_column(
        'alembic_version',
        'version_num',
        existing_type=sa.String(length=32),
        type_=sa.String(length=128),
        existing_nullable=False,
    )

    op.create_table(
        "billing_checkout_sessions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_profile_id", sa.String(length=36), nullable=False),
        sa.Column("target_plan_code", sa.String(length=32), nullable=False),
        sa.Column("provider", sa.String(length=64), nullable=False, server_default="feexpay"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="created"),
        sa.Column("amount_minor", sa.Integer(), nullable=False),
        sa.Column("currency_iso", sa.String(length=8), nullable=False, server_default="XOF"),
        sa.Column("external_reference", sa.String(length=128), nullable=False),
        sa.Column("provider_transaction_id", sa.String(length=64), nullable=True),
        sa.Column("provider_transaction_reference", sa.String(length=128), nullable=True),
        sa.Column("provider_status", sa.String(length=64), nullable=True),
        sa.Column("provider_payment_token", sa.String(length=255), nullable=True),
        sa.Column("provider_payment_url", sa.Text(), nullable=True),
        sa.Column("callback_url", sa.Text(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("canceled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["user_profile_id"], ["user_profiles.id"], name="fk_billing_checkout_sessions_profile", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_billing_checkout_sessions"),
        sa.UniqueConstraint("external_reference", name="uq_billing_checkout_sessions_reference"),
        sa.UniqueConstraint("provider", "provider_transaction_id", name="uq_billing_checkout_sessions_provider_transaction"),
    )
    op.create_index(
        "ix_billing_checkout_sessions_profile_created",
        "billing_checkout_sessions",
        ["user_profile_id", "created_at"],
    )
    op.create_index("ix_billing_checkout_sessions_status", "billing_checkout_sessions", ["status"])

    op.create_table(
        "billing_webhook_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("provider", sa.String(length=64), nullable=False, server_default="feexpay"),
        sa.Column("provider_event_id", sa.String(length=128), nullable=True),
        sa.Column("event_type", sa.String(length=128), nullable=True),
        sa.Column("checkout_session_id", sa.String(length=36), nullable=True),
        sa.Column("payload_sha256", sa.String(length=64), nullable=False),
        sa.Column("signature_header", sa.Text(), nullable=True),
        sa.Column("headers_json", sa.JSON(), nullable=True),
        sa.Column("payload_json", sa.JSON(), nullable=True),
        sa.Column("processing_status", sa.String(length=32), nullable=False, server_default="received"),
        sa.Column("error_detail", sa.Text(), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["checkout_session_id"], ["billing_checkout_sessions.id"], name="fk_billing_webhook_events_checkout_session", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_billing_webhook_events"),
        sa.UniqueConstraint("provider", "payload_sha256", name="uq_billing_webhook_events_provider_payload_sha"),
    )
    op.create_index(
        "ix_billing_webhook_events_provider_event",
        "billing_webhook_events",
        ["provider", "provider_event_id"],
    )
    op.create_index("ix_billing_webhook_events_received", "billing_webhook_events", ["received_at"])


def downgrade() -> None:
    op.drop_index("ix_billing_webhook_events_received", table_name="billing_webhook_events")
    op.drop_index("ix_billing_webhook_events_provider_event", table_name="billing_webhook_events")
    op.drop_table("billing_webhook_events")

    op.drop_index("ix_billing_checkout_sessions_status", table_name="billing_checkout_sessions")
    op.drop_index("ix_billing_checkout_sessions_profile_created", table_name="billing_checkout_sessions")
    op.drop_table("billing_checkout_sessions")
