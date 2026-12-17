"""Bounded structured customer feedback; no free-text or personal data."""
import sqlalchemy as sa
from alembic import op

revision='013'
down_revision='012'
branch_labels=None
depends_on=None


def upgrade():
    op.create_table('product_feedback',sa.Column('id',sa.String(64),primary_key=True),
        sa.Column('visitor_hash',sa.String(64),nullable=False),sa.Column('category',sa.String(24),nullable=False),
        sa.Column('shoe_id',sa.Integer,sa.ForeignKey('shoes.id')),sa.Column('offer_key',sa.String(100)),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),
        sa.CheckConstraint("category IN ('helpful','not_helpful','price_wrong','out_of_stock','wrong_product')",name='ck_product_feedback_category'))
    op.create_index('ix_product_feedback_created_at','product_feedback',['created_at'])


def downgrade():
    op.drop_table('product_feedback')
