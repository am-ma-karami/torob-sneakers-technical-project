"""Private server-side business funnel, without raw request content."""
import sqlalchemy as sa
from alembic import op

revision='012'
down_revision='011'
branch_labels=None
depends_on=None


def upgrade():
    op.create_table('product_outcomes',
        sa.Column('id',sa.String(64),primary_key=True),
        sa.Column('visitor_hash',sa.String(64),nullable=False),
        sa.Column('kind',sa.String(12),nullable=False),
        sa.Column('outcome',sa.String(16),nullable=False),
        sa.Column('candidate_count',sa.Integer,nullable=False),
        sa.Column('buyable_count',sa.Integer,nullable=False),
        sa.Column('duration_ms',sa.Integer,nullable=False),
        sa.Column('clarification_count',sa.Integer),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),
        sa.CheckConstraint("kind IN ('search','advisor','click')",name='ck_product_outcome_kind'),
        sa.CheckConstraint("outcome IN ('result','clarification','click')",name='ck_product_outcome_state'),
        sa.CheckConstraint('candidate_count >= 0 AND buyable_count >= 0 AND buyable_count <= candidate_count',name='ck_product_outcome_counts'),
        sa.CheckConstraint('duration_ms >= 0',name='ck_product_outcome_duration'))
    op.create_index('ix_product_outcomes_created_at','product_outcomes',['created_at'])


def downgrade():
    op.drop_table('product_outcomes')
