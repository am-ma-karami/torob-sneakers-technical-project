"""Append-only, independently reviewed listing quality evidence."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "011"
down_revision = "010"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("offer_quality_evidence",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("shoe_id", sa.Integer, nullable=False),
        sa.Column("offer_key", sa.String(100), nullable=False),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("payload", JSONB, nullable=False),
        sa.ForeignKeyConstraint(["shoe_id", "offer_key"],
            ["offer_listings.shoe_id", "offer_listings.key"], ondelete="CASCADE"))
    op.create_index("ix_offer_quality_latest", "offer_quality_evidence", ["offer_key", "captured_at"])


def downgrade():
    op.drop_table("offer_quality_evidence")
