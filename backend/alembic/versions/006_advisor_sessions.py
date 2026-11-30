"""Expiring, server-owned multi-turn advisor state."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "006"
down_revision = "005"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("advisor_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("state", JSONB, nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_request_id", sa.String(36)),
        sa.Column("last_request_digest", sa.String(64)),
        sa.CheckConstraint("version >= 0", name="ck_advisor_version"))
    op.create_index("ix_advisor_sessions_expires_at", "advisor_sessions", ["expires_at"])


def downgrade():
    op.drop_table("advisor_sessions")
