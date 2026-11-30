"""Separate multilingual text space; never reinterpret CLIP vectors."""
import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import VECTOR
from sqlalchemy.dialects.postgresql import JSONB

revision = '008'
down_revision = '007'
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint('ck_embedding_model_dimensions','embedding_models',type_='check')
    op.create_check_constraint('ck_embedding_model_dimensions','embedding_models','dimensions IN (384, 512)')
    op.create_table('product_text_embeddings',
        sa.Column('shoe_id',sa.Integer,sa.ForeignKey('shoes.id',ondelete='CASCADE'),primary_key=True),
        sa.Column('model_key',sa.String(64),sa.ForeignKey('embedding_models.key'),primary_key=True),
        sa.Column('embedding',VECTOR(384),nullable=False),
        sa.Column('content_hash',sa.String(64),nullable=False),
        sa.Column('provenance',JSONB,nullable=False),
        sa.CheckConstraint('abs(vector_norm(embedding) - 1) < 0.0001',name='ck_text_embedding_unit_norm'))


def downgrade():
    op.drop_table('product_text_embeddings')
    # Keep the broader descriptor constraint: historical model provenance must survive.
