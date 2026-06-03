"""Add investor profile assessment storage."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0011_investor_profile_assessment"
down_revision = "0010_billing_checkout_and_webhooks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "investor_profile_assessments",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_profile_id", sa.String(length=36), nullable=False),
        sa.Column("assessment_json", sa.JSON(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(
            ["user_profile_id"],
            ["user_profiles.id"],
            name="fk_investor_profile_assessments_user_profile_id_user_profiles",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_investor_profile_assessments"),
        sa.UniqueConstraint("user_profile_id", name="uq_investor_profile_assessments_profile"),
    )
    op.create_index(
        "ix_investor_profile_assessments_profile_updated",
        "investor_profile_assessments",
        ["user_profile_id", "updated_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_investor_profile_assessments_profile_updated", table_name="investor_profile_assessments")
    op.drop_table("investor_profile_assessments")
