"""Enquiry workflow and optional student sections."""
from alembic import op
import sqlalchemy as sa
revision = '20261227_0007'
down_revision = '20261227_0006'
branch_labels = None
depends_on = None
def upgrade():
    op.add_column('admission_applications', sa.Column('target_class_id', sa.Uuid(), nullable=True))
    op.create_foreign_key('fk_admission_target_class', 'admission_applications', 'classes', ['target_class_id'], ['id'], ondelete='RESTRICT')
    op.add_column('students', sa.Column('admission_id', sa.Uuid(), nullable=True))
    op.create_foreign_key('fk_student_admission', 'students', 'admission_applications', ['admission_id'], ['id'], ondelete='RESTRICT')
    op.create_unique_constraint('uq_student_admission_id', 'students', ['admission_id'])
    op.alter_column('students', 'section_id', nullable=True)
    op.alter_column('student_attendance', 'section_id', nullable=True)
    op.execute("UPDATE admission_applications SET status = CASE status WHEN 'INQUIRY' THEN 'ENQUIRY' WHEN 'APPLICATION' THEN 'APPLIED' WHEN 'DOCUMENT_CHECK' THEN 'APPLIED' ELSE status END")
    op.execute('UPDATE students SET admission_id = a.id FROM admission_applications a WHERE a.student_id = students.id')
    op.execute('UPDATE admission_applications a SET target_class_id = s.class_id FROM students s WHERE a.student_id = s.id')
def downgrade():
    op.drop_constraint('uq_student_admission_id', 'students')
    op.drop_constraint('fk_student_admission', 'students', type_='foreignkey')
    op.drop_column('students', 'admission_id')
    op.drop_constraint('fk_admission_target_class', 'admission_applications', type_='foreignkey')
    op.drop_column('admission_applications', 'target_class_id')
    # Nullable sections are retained to preserve enrolled records.
