"""Add WhatsApp linkage, verification challenges and delivery history."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0009_whatsapp_service_schema"
down_revision = "0008_auth_and_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "whatsapp_accounts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_profile_id", sa.String(length=36), nullable=False),
        sa.Column("phone_e164", sa.String(length=32), nullable=True),
        sa.Column("verification_status", sa.String(length=32), nullable=False, server_default="unlinked"),
        sa.Column("provider_name", sa.String(length=64), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verification_requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("opt_in_captured_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("opt_out_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_inbound_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_outbound_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["user_profile_id"], ["user_profiles.id"], name="fk_whatsapp_accounts_user_profile_id_user_profiles", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_whatsapp_accounts"),
        sa.UniqueConstraint("user_profile_id", name="uq_whatsapp_accounts_profile"),
        sa.UniqueConstraint("phone_e164", name="uq_whatsapp_accounts_phone"),
    )
    op.create_index("ix_whatsapp_accounts_status", "whatsapp_accounts", ["verification_status"])

    op.create_table(
        "whatsapp_verification_challenges",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_profile_id", sa.String(length=36), nullable=False),
        sa.Column("whatsapp_account_id", sa.String(length=36), nullable=True),
        sa.Column("phone_e164", sa.String(length=32), nullable=False),
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("attempts_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("provider_name", sa.String(length=64), nullable=True),
        sa.Column("provider_message_id", sa.String(length=128), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["user_profile_id"], ["user_profiles.id"], name="fk_wa_verif_challenges_profile", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["whatsapp_account_id"], ["whatsapp_accounts.id"], name="fk_wa_verif_challenges_account", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_whatsapp_verification_challenges"),
    )
    op.create_index(
        "ix_whatsapp_verification_challenges_profile_created",
        "whatsapp_verification_challenges",
        ["user_profile_id", "created_at"],
    )
    op.create_index(
        "ix_whatsapp_verification_challenges_phone_created",
        "whatsapp_verification_challenges",
        ["phone_e164", "created_at"],
    )

    op.create_table(
        "whatsapp_messages",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_profile_id", sa.String(length=36), nullable=False),
        sa.Column("whatsapp_account_id", sa.String(length=36), nullable=True),
        sa.Column("analysis_run_id", sa.String(length=36), nullable=True),
        sa.Column("company_symbol", sa.String(length=24), nullable=True),
        sa.Column("company_name_snapshot", sa.String(length=255), nullable=True),
        sa.Column("direction", sa.String(length=16), nullable=False, server_default="outbound"),
        sa.Column("message_kind", sa.String(length=32), nullable=False),
        sa.Column("trigger_source", sa.String(length=16), nullable=True),
        sa.Column("recipient_phone_e164", sa.String(length=32), nullable=True),
        sa.Column("asset_types_json", sa.JSON(), nullable=True),
        sa.Column("body_text", sa.Text(), nullable=False),
        sa.Column("provider_name", sa.String(length=64), nullable=True),
        sa.Column("provider_message_id", sa.String(length=128), nullable=True),
        sa.Column("provider_status", sa.String(length=32), nullable=False, server_default="queued"),
        sa.Column("error_detail", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["analysis_run_id"], ["analysis_runs.id"], name="fk_whatsapp_messages_analysis_run_id_analysis_runs", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_profile_id"], ["user_profiles.id"], name="fk_whatsapp_messages_user_profile_id_user_profiles", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["whatsapp_account_id"], ["whatsapp_accounts.id"], name="fk_whatsapp_messages_whatsapp_account_id_whatsapp_accounts", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_whatsapp_messages"),
        sa.UniqueConstraint("provider_name", "provider_message_id", name="uq_whatsapp_messages_provider_message"),
    )
    op.create_index("ix_whatsapp_messages_profile_created", "whatsapp_messages", ["user_profile_id", "created_at"])
    op.create_index("ix_whatsapp_messages_account_created", "whatsapp_messages", ["whatsapp_account_id", "created_at"])
    op.create_index("ix_whatsapp_messages_analysis_created", "whatsapp_messages", ["analysis_run_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_whatsapp_messages_analysis_created", table_name="whatsapp_messages")
    op.drop_index("ix_whatsapp_messages_account_created", table_name="whatsapp_messages")
    op.drop_index("ix_whatsapp_messages_profile_created", table_name="whatsapp_messages")
    op.drop_table("whatsapp_messages")

    op.drop_index("ix_whatsapp_verification_challenges_phone_created", table_name="whatsapp_verification_challenges")
    op.drop_index("ix_whatsapp_verification_challenges_profile_created", table_name="whatsapp_verification_challenges")
    op.drop_table("whatsapp_verification_challenges")

    op.drop_index("ix_whatsapp_accounts_status", table_name="whatsapp_accounts")
    op.drop_table("whatsapp_accounts")
