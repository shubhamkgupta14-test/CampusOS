"""Move session placement into immutable enrollment history."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision = '20261227_0009'
down_revision = '20261227_0008'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('student_enrollments',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('school_id', sa.Uuid(), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('student_id', sa.Uuid(), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('academic_session_id', sa.Uuid(), sa.ForeignKey('academic_sessions.id', ondelete='RESTRICT'), nullable=False, index=True),
        sa.Column('class_id', sa.Uuid(), sa.ForeignKey('classes.id', ondelete='RESTRICT'), nullable=False, index=True),
        sa.Column('section_id', sa.Uuid(), sa.ForeignKey('sections.id', ondelete='RESTRICT'), nullable=True, index=True),
        sa.Column('roll_no', sa.Integer(), nullable=False),
        sa.Column('status', postgresql.ENUM('ACTIVE', 'INACTIVE', name='studentstatus', create_type=False), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('school_id', 'student_id', 'academic_session_id', name='uq_enrollment_student_session'))
    op.execute('INSERT INTO student_enrollments (id, school_id, student_id, academic_session_id, class_id, section_id, roll_no, status, created_at, updated_at) SELECT id, school_id, id, academic_session_id, class_id, section_id, roll_no, status, created_at, updated_at FROM students')
    op.create_index('uq_enrollment_roll_with_section', 'student_enrollments', ['school_id', 'academic_session_id', 'class_id', 'section_id', 'roll_no'], unique=True, postgresql_where=sa.text('section_id IS NOT NULL'))
    op.create_index('uq_enrollment_roll_without_section', 'student_enrollments', ['school_id', 'academic_session_id', 'class_id', 'roll_no'], unique=True, postgresql_where=sa.text('section_id IS NULL'))
    op.create_table('student_promotion_actions',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('school_id', sa.Uuid(), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('batch_id', sa.Uuid(), nullable=False, index=True),
        sa.Column('source_enrollment_id', sa.Uuid(), sa.ForeignKey('student_enrollments.id', ondelete='CASCADE'), nullable=False),
        sa.Column('to_session_id', sa.Uuid(), sa.ForeignKey('academic_sessions.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('target_enrollment_id', sa.Uuid(), sa.ForeignKey('student_enrollments.id', ondelete='SET NULL')),
        sa.Column('action', sa.String(12), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('school_id', 'source_enrollment_id', name='uq_promotion_source_once'))
    for column in ['academic_session_id', 'class_id', 'section_id', 'roll_no', 'status']:
        op.drop_column('students', column)

def downgrade():
    raise RuntimeError('Session history cannot be collapsed safely into students. Restore a pre-migration backup to downgrade.')
