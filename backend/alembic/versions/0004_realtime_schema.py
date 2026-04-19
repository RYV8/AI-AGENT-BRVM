"""Add realtime intraday snapshots and events schema."""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0004_realtime_schema"
down_revision = "0003_knowledge_sentiment_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "price_intraday",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=False),
        sa.Column("snapshot_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_price", sa.Numeric(precision=18, scale=6), nullable=False),
        sa.Column("day_change_pct", sa.Float(), nullable=True),
        sa.Column("cumulative_volume", sa.BigInteger(), nullable=True),
        sa.Column("source_id", sa.String(length=36), nullable=False),
        sa.Column("source_payload_id", sa.String(length=36), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["source_id"], ["source_registry.id"], name="fk_price_intraday_source_id_source_registry"),
        sa.ForeignKeyConstraint(["source_payload_id"], ["raw_http_payloads.id"], name="fk_price_intraday_source_payload_id_raw_http_payloads"),
        sa.PrimaryKeyConstraint("id", name="pk_price_intraday"),
        sa.UniqueConstraint("company_symbol", "snapshot_time", "source_id", name="uq_intraday_symbol_time_source"),
    )
    op.create_index("ix_price_intraday_symbol_time", "price_intraday", ["company_symbol", "snapshot_time"])

    op.create_table(
        "realtime_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("company_symbol", sa.String(length=24), nullable=False),
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("message", sa.String(length=500), nullable=False),
        sa.Column("context_json", sa.JSON(), nullable=True),
        sa.Column("llm_explanation", sa.Text(), nullable=True),
        sa.Column("llm_status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id", name="pk_realtime_events"),
    )
    op.create_index("ix_realtime_events_symbol_time", "realtime_events", ["company_symbol", "event_time"])

    op.create_table(
        "alert_dispatches",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("event_id", sa.String(length=36), nullable=False),
        sa.Column("channel", sa.String(length=32), nullable=False),
        sa.Column("dispatch_status", sa.String(length=32), nullable=False, server_default="queued"),
        sa.Column("dispatched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["event_id"], ["realtime_events.id"], name="fk_alert_dispatches_event_id_realtime_events", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_alert_dispatches"),
    )
    op.create_index("ix_alert_dispatches_event_channel", "alert_dispatches", ["event_id", "channel"])


def downgrade() -> None:
    op.drop_index("ix_alert_dispatches_event_channel", table_name="alert_dispatches")
    op.drop_table("alert_dispatches")

    op.drop_index("ix_realtime_events_symbol_time", table_name="realtime_events")
    op.drop_table("realtime_events")

    op.drop_index("ix_price_intraday_symbol_time", table_name="price_intraday")
    op.drop_table("price_intraday")
