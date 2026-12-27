"""Session-scoped class monitors."""
from alembic import op
import sqlalchemy as sa
revision = '20261227_0010'
down_revision = '20261227_0009'
branch_labels = None
depends_on = None
def upgrade():
    op.create_table('class_monitors',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('school_id', sa.Uuid(), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('academic_session_id', sa.Uuid(), sa.ForeignKey('academic_sessions.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('class_id', sa.Uuid(), sa.ForeignKey('classes.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('section_id', sa.Uuid(), sa.ForeignKey('sections.id', ondelete='RESTRICT')),
        sa.Column('enrollment_id', sa.Uuid(), sa.ForeignKey('student_enrollments.id', ondelete='CASCADE'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index('uq_monitor_section', 'class_monitors', ['school_id', 'academic_session_id', 'class_id', 'section_id'], unique=True, postgresql_where=sa.text('section_id IS NOT NULL'))
    op.create_index('uq_monitor_no_section', 'class_monitors', ['school_id', 'academic_session_id', 'class_id'], unique=True, postgresql_where=sa.text('section_id IS NULL'))
def downgrade():
    op.drop_table('class_monitors')
