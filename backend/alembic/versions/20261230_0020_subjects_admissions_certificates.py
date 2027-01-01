"""Explicit class subjects, three-step admissions and shared certificate history."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision='20261230_0020'
down_revision='20261230_0019'
branch_labels=None
depends_on=None

def upgrade():
    op.execute("UPDATE admission_applications SET status=CASE WHEN status IN ('ENQUIRY','APPLIED') THEN 'PENDING' WHEN status='ENROLLED' THEN 'FINAL_ENROLLED' ELSE status END")
    op.create_check_constraint('admission_status','admission_applications',"status IN ('PENDING','APPROVED','REJECTED','FINAL_ENROLLED')")
    op.create_table('class_subjects',sa.Column('id',sa.Uuid(),primary_key=True),sa.Column('school_id',sa.Uuid(),sa.ForeignKey('schools.id',ondelete='CASCADE'),nullable=False),sa.Column('academic_session_id',sa.Uuid(),sa.ForeignKey('academic_sessions.id',ondelete='CASCADE'),nullable=False),sa.Column('class_id',sa.Uuid(),sa.ForeignKey('classes.id',ondelete='CASCADE'),nullable=False),sa.Column('subject_id',sa.Uuid(),sa.ForeignKey('subjects.id',ondelete='RESTRICT'),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),sa.Column('updated_at',sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),sa.UniqueConstraint('school_id','academic_session_id','class_id','subject_id',name='uq_class_subject_session'))
    op.create_index('ix_class_subjects_school_id','class_subjects',['school_id'])
    op.execute("INSERT INTO class_subjects(id,school_id,academic_session_id,class_id,subject_id) SELECT md5(school_id::text||academic_session_id::text||class_id::text||subject_id::text)::uuid,school_id,academic_session_id,class_id,subject_id FROM timetable_slots GROUP BY school_id,academic_session_id,class_id,subject_id")
    op.create_table('certificates',sa.Column('id',sa.Uuid(),primary_key=True),sa.Column('school_id',sa.Uuid(),sa.ForeignKey('schools.id',ondelete='CASCADE'),nullable=False),sa.Column('academic_session_id',sa.Uuid(),sa.ForeignKey('academic_sessions.id',ondelete='RESTRICT')),sa.Column('recipient_type',sa.String(10),nullable=False),sa.Column('student_id',sa.Uuid(),sa.ForeignKey('students.id',ondelete='RESTRICT')),sa.Column('teacher_id',sa.Uuid(),sa.ForeignKey('teachers.id',ondelete='RESTRICT')),sa.Column('certificate_type',sa.String(30),nullable=False),sa.Column('certificate_no',sa.String(100),nullable=False),sa.Column('purpose',sa.String(500),nullable=False,server_default=''),sa.Column('snapshot_data',postgresql.JSONB(),nullable=False),sa.Column('issued_by',sa.Uuid(),sa.ForeignKey('users.id',ondelete='SET NULL')),sa.Column('issued_at',sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),sa.Column('sequence_no',sa.Integer(),nullable=False),sa.Column('request_id',sa.Uuid()),sa.Column('request_data',sa.JSON(),nullable=False,server_default='{}'),sa.UniqueConstraint('school_id','certificate_no',name='uq_certificate_number'),sa.UniqueConstraint('school_id','request_id',name='uq_certificate_request'),sa.CheckConstraint("(recipient_type='STUDENT' AND student_id IS NOT NULL AND teacher_id IS NULL) OR (recipient_type='TEACHER' AND teacher_id IS NOT NULL AND student_id IS NULL)",name='ck_certificate_recipient'))
    for field in ['school_id','student_id','teacher_id']:
        op.create_index('ix_certificates_'+field,'certificates',[field])
    op.execute("""INSERT INTO certificates(id,school_id,academic_session_id,recipient_type,student_id,teacher_id,certificate_type,certificate_no,purpose,snapshot_data,issued_at,sequence_no)
      SELECT id,school_id,academic_session_id,recipient_type,student_id,teacher_id,kind,document_no,COALESCE(snapshot->>'purpose',''),snapshot::jsonb||jsonb_build_object('recipient_type',recipient_type,'certificate_type',kind,'certificate_no',document_no,'recipient_name',COALESCE(snapshot->>'student_name',snapshot->>'teacher_name'),'recipient_code',COALESCE(snapshot->>'admission_no',snapshot->>'employee_code'),'theme_color','#334155','template_version',0),created_at,row_number() OVER(PARTITION BY school_id ORDER BY created_at,id)
      FROM (SELECT d.id,d.school_id,e.academic_session_id,'STUDENT' AS recipient_type,d.student_id,NULL::uuid AS teacher_id,d.kind,d.document_no,d.snapshot,d.created_at FROM student_documents d JOIN student_enrollments e ON e.id=d.enrollment_id
      UNION ALL SELECT d.id,d.school_id,NULL::uuid,'TEACHER',NULL::uuid,d.teacher_id,d.kind,d.document_no,d.snapshot,d.created_at FROM teacher_documents d) legacy""")

def downgrade():
    op.drop_table('certificates')
    op.drop_table('class_subjects')
    op.drop_constraint('admission_status','admission_applications',type_='check')
    op.execute("UPDATE admission_applications SET status=CASE WHEN status='PENDING' THEN 'ENQUIRY' WHEN status='FINAL_ENROLLED' THEN 'ENROLLED' ELSE status END")
