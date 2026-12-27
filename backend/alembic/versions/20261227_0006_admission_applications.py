"""Separate pre-enrollment applications from students."""
from alembic import op
import sqlalchemy as sa
revision = '20261227_0006'
down_revision = '20261227_0005'
branch_labels = None
depends_on = None
def upgrade():
    op.create_table('admission_applications',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('school_id', sa.Uuid(), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('full_name', sa.String(160), nullable=False),
        sa.Column('guardian_name', sa.String(160), nullable=False),
        sa.Column('guardian_phone', sa.String(30), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('documents_checked', sa.Boolean(), nullable=False),
        sa.Column('details', sa.JSON(), nullable=False),
        sa.Column('student_id', sa.Uuid(), sa.ForeignKey('students.id', ondelete='RESTRICT'), unique=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
def downgrade():
    op.drop_table('admission_applications')
