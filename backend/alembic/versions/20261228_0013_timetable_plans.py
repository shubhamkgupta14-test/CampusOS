"""Persist timetable school-day configuration, including free periods."""
from alembic import op
import sqlalchemy as sa

revision = '20261228_0013'
down_revision = '20261228_0012'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('timetable_plans',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('school_id', sa.Uuid(), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('academic_session_id', sa.Uuid(), sa.ForeignKey('academic_sessions.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('class_id', sa.Uuid(), sa.ForeignKey('classes.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('section_id', sa.Uuid(), sa.ForeignKey('sections.id', ondelete='RESTRICT'), nullable=True),
        sa.Column('configuration', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index('uq_timetable_plan_section', 'timetable_plans', ['school_id', 'academic_session_id', 'class_id', 'section_id'], unique=True, postgresql_where=sa.text('section_id IS NOT NULL'))
    op.create_index('uq_timetable_plan_class', 'timetable_plans', ['school_id', 'academic_session_id', 'class_id'], unique=True, postgresql_where=sa.text('section_id IS NULL'))


def downgrade():
    op.drop_table('timetable_plans')
