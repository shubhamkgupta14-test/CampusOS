"""Repair conflicting roll numbers and enforce placement uniqueness."""
from alembic import op
import sqlalchemy as sa
revision = '20261227_0008'
down_revision = '20261227_0007'
branch_labels = None
depends_on = None

def upgrade():
    connection = op.get_bind()
    connection.execute(sa.text('LOCK TABLE students IN SHARE ROW EXCLUSIVE MODE'))
    rows = connection.execute(sa.text('SELECT id, school_id, academic_session_id, class_id, section_id, roll_no FROM students ORDER BY created_at, id')).mappings().all()
    maxima = {}
    for row in rows:
        group = (row['school_id'], row['academic_session_id'], row['class_id'], row['section_id'])
        maxima[group] = max(maxima.get(group, 0), row['roll_no'])
    seen = set()
    changed = 0
    for row in rows:
        group = (row['school_id'], row['academic_session_id'], row['class_id'], row['section_id'])
        key = (*group, row['roll_no'])
        if key in seen:
            maxima[group] += 1
            connection.execute(sa.text('UPDATE students SET roll_no = :roll WHERE id = :id'), dict(roll=maxima[group], id=row['id']))
            changed += 1
        else:
            seen.add(key)
    print(f'Renumbered {changed} conflicting student roll number(s); preserved all other roll numbers.')
    op.create_index('uq_student_roll_with_section', 'students', ['school_id', 'academic_session_id', 'class_id', 'section_id', 'roll_no'], unique=True, postgresql_where=sa.text('section_id IS NOT NULL'))
    op.create_index('uq_student_roll_without_section', 'students', ['school_id', 'academic_session_id', 'class_id', 'roll_no'], unique=True, postgresql_where=sa.text('section_id IS NULL'))

def downgrade():
    op.drop_index('uq_student_roll_without_section', table_name='students')
    op.drop_index('uq_student_roll_with_section', table_name='students')
    # Repaired roll numbers are retained.
