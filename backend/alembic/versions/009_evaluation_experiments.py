"""Versioned evaluation experiments and independent human annotations."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "009"
down_revision = "008"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "evaluation_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("mode", sa.String(12), nullable=False),
        sa.Column("profile", sa.String(16), nullable=False),
        sa.Column("suite_version", sa.String(60), nullable=False),
        sa.Column("suite_hash", sa.String(64), nullable=False),
        sa.Column("evaluator_hash", sa.String(64), nullable=False),
        sa.Column("code_hash", sa.String(64), nullable=False),
        sa.Column("corpus_hash", sa.String(64)),
        sa.Column("provenance", JSONB, nullable=False),
        sa.Column("suite_snapshot", JSONB, nullable=False),
        sa.Column("repetitions", sa.Integer, nullable=False),
        sa.Column("max_calls", sa.Integer, nullable=False),
        sa.Column("completed", sa.Integer, nullable=False),
        sa.Column("total", sa.Integer, nullable=False),
        sa.Column("cancel_requested", sa.Boolean, nullable=False),
        sa.Column("summary", JSONB, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("lease_owner", sa.String(36)),
        sa.Column("lease_until", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_evaluation_runs_created_at", "evaluation_runs", ["created_at"])
    op.create_index(
        "uq_evaluation_active",
        "evaluation_runs",
        [sa.text("(1)")],
        unique=True,
        postgresql_where=sa.text("status IN ('queued','running')"),
    )
    op.create_table(
        "evaluation_results",
        sa.Column(
            "run_id", sa.String(36), sa.ForeignKey("evaluation_runs.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("case_id", sa.String(80), primary_key=True),
        sa.Column("trial", sa.Integer, primary_key=True),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("elapsed_ms", sa.Float, nullable=False),
        sa.Column("checks", JSONB, nullable=False),
        sa.Column("actual", JSONB, nullable=False),
        sa.Column("usage", JSONB, nullable=False),
        sa.Column("reason", sa.String(100)),
    )
    op.create_table(
        "evaluation_reviews",
        sa.Column(
            "run_id", sa.String(36), sa.ForeignKey("evaluation_runs.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("case_id", sa.String(80), primary_key=True),
        sa.Column("trial", sa.Integer, primary_key=True),
        sa.Column("reviewer_id", sa.Integer, sa.ForeignKey("admin_users.id"), primary_key=True),
        sa.Column("scores", JSONB, nullable=False),
        sa.Column("note", sa.Text, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    for name in ["evaluation_reviews", "evaluation_results", "evaluation_runs"]:
        op.drop_table(name)
