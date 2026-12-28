"""Student profiles, session results and office timetable."""
from alembic import op
import sqlalchemy as sa

revision = '20261228_0012'
down_revision = '20261227_0011'
branch_labels = None
depends_on = None


def base_columns():
    return [sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('school_id', sa.Uuid(), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)]


def upgrade():
    op.add_column('students', sa.Column('profile_data', sa.JSON(), server_default='{}', nullable=False))
    op.alter_column('students', 'gender', nullable=True)
    op.alter_column('students', 'dob', nullable=True)
    op.add_column('student_enrollments', sa.Column('remarks', sa.String(1000), server_default='', nullable=False))
    op.create_table('student_results', *base_columns(),
        sa.Column('enrollment_id', sa.Uuid(), sa.ForeignKey('student_enrollments.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('subject_id', sa.Uuid(), sa.ForeignKey('subjects.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('assessment_name', sa.String(80), nullable=False),
        sa.Column('marks_obtained', sa.Numeric(7, 2), nullable=False),
        sa.Column('maximum_marks', sa.Numeric(7, 2), nullable=False),
        sa.Column('remarks', sa.String(1000), server_default='', nullable=False),
        sa.UniqueConstraint('school_id', 'enrollment_id', 'subject_id', 'assessment_name', name='uq_student_result_assessment'),
        sa.CheckConstraint('maximum_marks > 0 AND marks_obtained >= 0 AND marks_obtained <= maximum_marks', name='ck_student_result_marks'))
    op.create_table('timetable_slots', *base_columns(),
        sa.Column('academic_session_id', sa.Uuid(), sa.ForeignKey('academic_sessions.id', ondelete='RESTRICT'), nullable=False, index=True),
        sa.Column('class_id', sa.Uuid(), sa.ForeignKey('classes.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('section_id', sa.Uuid(), sa.ForeignKey('sections.id', ondelete='RESTRICT'), nullable=True),
        sa.Column('subject_id', sa.Uuid(), sa.ForeignKey('subjects.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('teacher_id', sa.Uuid(), sa.ForeignKey('teachers.id', ondelete='RESTRICT'), nullable=False, index=True),
        sa.Column('weekday', sa.Integer(), nullable=False), sa.Column('period_number', sa.Integer(), nullable=False),
        sa.Column('start_minute', sa.Integer(), nullable=False), sa.Column('end_minute', sa.Integer(), nullable=False),
        sa.CheckConstraint('weekday BETWEEN 0 AND 6 AND period_number > 0 AND start_minute >= 0 AND end_minute <= 1439 AND end_minute > start_minute', name='ck_timetable_slot_time'))
    op.create_index('uq_timetable_section_period', 'timetable_slots', ['school_id', 'academic_session_id', 'class_id', 'section_id', 'weekday', 'period_number'], unique=True, postgresql_where=sa.text('section_id IS NOT NULL'))
    op.create_index('uq_timetable_class_period', 'timetable_slots', ['school_id', 'academic_session_id', 'class_id', 'weekday', 'period_number'], unique=True, postgresql_where=sa.text('section_id IS NULL'))


def downgrade():
    op.drop_table('timetable_slots')
    op.drop_table('student_results')
    op.drop_column('student_enrollments', 'remarks')
    missing = op.get_bind().execute(sa.text('SELECT count(*) FROM students WHERE gender IS NULL OR dob IS NULL')).scalar()
    if missing:
        raise RuntimeError('Complete missing student gender/date of birth values before downgrading this migration')
    op.alter_column('students', 'gender', nullable=False)
    op.alter_column('students', 'dob', nullable=False)
    op.drop_column('students', 'profile_data')
