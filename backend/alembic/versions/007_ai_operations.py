"""Bounded AI operations, budgets, metrics and observed image versions."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "007"
down_revision = "006"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('ai_jobs',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('owner', sa.String(64), nullable=False),
        sa.Column('kind', sa.String(24), nullable=False),
        sa.Column('status', sa.String(16), nullable=False),
        sa.Column('payload', JSONB, nullable=False),
        sa.Column('output', JSONB),
        sa.Column('lease', sa.String(36)),
        sa.Column('lease_until', sa.DateTime(timezone=True)),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_ai_jobs_owner', 'ai_jobs', ['owner'])
    op.create_index('ix_ai_jobs_expires_at', 'ai_jobs', ['expires_at'])
    op.create_table('ai_budgets',
        sa.Column('key', sa.String(160), primary_key=True),
        sa.Column('used', sa.Integer, nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_ai_budgets_expires_at', 'ai_budgets', ['expires_at'])
    op.create_table('ai_metrics',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('purpose', sa.String(32), nullable=False),
        sa.Column('model', sa.String(100), nullable=False),
        sa.Column('status', sa.String(32), nullable=False),
        sa.Column('elapsed_ms', sa.Float, nullable=False),
        sa.Column('input_tokens', sa.Integer),
        sa.Column('output_tokens', sa.Integer),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_ai_metrics_created_at', 'ai_metrics', ['created_at'])
    op.create_table('product_image_versions',
        sa.Column('shoe_id', sa.Integer, primary_key=True),
        sa.Column('url', sa.String(2048), nullable=False),
        sa.Column('sha256', sa.String(64), nullable=False),
        sa.Column('checked_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_product_image_versions_checked_at', 'product_image_versions', ['checked_at'])


def downgrade():
    for table in ['product_image_versions', 'ai_metrics', 'ai_budgets', 'ai_jobs']:
        op.drop_table(table)
