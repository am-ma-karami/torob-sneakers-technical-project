"""Local agent traces and manually specified KPI evaluation records."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "010"
down_revision = "009"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("ai_traces",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("parent_trace_id", sa.String(32)),
        sa.Column("operation", sa.String(24), nullable=False),
        sa.Column("route", sa.String(100), nullable=False),
        sa.Column("http_status", sa.Integer, nullable=False),
        sa.Column("outcome", sa.String(40), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("elapsed_ms", sa.Float, nullable=False),
        sa.Column("source", sa.String(20), nullable=False),
        sa.Column("provenance", JSONB, nullable=False),
        sa.Column("detail", JSONB, nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False))
    for name in ["parent_trace_id", "started_at", "expires_at"]:
        op.create_index("ix_ai_traces_" + name, "ai_traces", [name])
    op.create_index("ix_ai_traces_window", "ai_traces", ["source", "started_at", "operation"])
    op.create_table("observability_evaluations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("suite_hash", sa.String(64), nullable=False),
        sa.Column("code_hash", sa.String(64), nullable=False),
        sa.Column("snapshot", JSONB, nullable=False),
        sa.Column("results", JSONB, nullable=False),
        sa.Column("summary", JSONB, nullable=False))


def downgrade():
    op.drop_table("observability_evaluations")
    op.drop_table("ai_traces")
