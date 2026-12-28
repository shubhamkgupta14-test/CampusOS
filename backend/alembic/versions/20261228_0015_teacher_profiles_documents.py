"""Teacher profiles, class eligibility and immutable staff documents."""
from alembic import op
import sqlalchemy as sa

revision = '20261228_0015'
down_revision = '20261228_0014'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('teachers', sa.Column('profile_data', sa.JSON(), nullable=False, server_default='{}'))
    op.add_column('teachers', sa.Column('eligible_class_ids', sa.JSON(), nullable=True))
    op.execute("UPDATE teachers t SET eligible_class_ids = COALESCE((SELECT json_agg(c.id ORDER BY c.name) FROM classes c WHERE c.school_id = t.school_id), '[]'::json)")
    op.create_table('teacher_documents',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('school_id', sa.Uuid(), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('teacher_id', sa.Uuid(), sa.ForeignKey('teachers.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('kind', sa.String(24), nullable=False), sa.Column('document_no', sa.String(80), nullable=False),
        sa.Column('sequence_no', sa.Integer(), nullable=False), sa.Column('request_id', sa.Uuid(), nullable=False),
        sa.Column('snapshot', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('school_id', 'sequence_no', name='uq_teacher_doc_sequence'),
        sa.UniqueConstraint('school_id', 'request_id', name='uq_teacher_doc_request'))


def downgrade():
    op.drop_table('teacher_documents')
    op.drop_column('teachers', 'eligible_class_ids')
    op.drop_column('teachers', 'profile_data')
