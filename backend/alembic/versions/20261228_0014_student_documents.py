"""Immutable printable student document snapshots."""
from alembic import op
import sqlalchemy as sa

revision = '20261228_0014'
down_revision = '20261228_0013'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('student_documents',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('school_id', sa.Uuid(), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('student_id', sa.Uuid(), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('enrollment_id', sa.Uuid(), sa.ForeignKey('student_enrollments.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('kind', sa.String(20), nullable=False), sa.Column('document_no', sa.String(80), nullable=False),
        sa.Column('sequence_no', sa.Integer(), nullable=False), sa.Column('request_id', sa.Uuid(), nullable=False),
        sa.Column('request_data', sa.JSON(), nullable=False), sa.Column('snapshot', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('school_id', 'sequence_no', name='uq_document_school_sequence'),
        sa.UniqueConstraint('school_id', 'request_id', name='uq_document_school_request'))


def downgrade():
    op.drop_table('student_documents')
