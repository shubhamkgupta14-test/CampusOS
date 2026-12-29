"""School calendar events and holidays."""
from alembic import op
import sqlalchemy as sa

revision = '20261229_0017'
down_revision = '20261228_0016'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('school_events',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('school_id', sa.Uuid(), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False),
        sa.Column('title', sa.String(160), nullable=False),
        sa.Column('description', sa.String(2000), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=False),
        sa.Column('is_holiday', sa.Boolean(), nullable=False),
        sa.Column('location', sa.String(200), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index('ix_school_events_school_id', 'school_events', ['school_id'])


def downgrade():
    op.drop_table('school_events')
