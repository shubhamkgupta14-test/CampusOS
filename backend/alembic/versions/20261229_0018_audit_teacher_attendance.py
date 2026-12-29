"""Compact audit trail and teacher attendance."""
from alembic import op
import sqlalchemy as sa
revision = '20261229_0018'
down_revision = '20261229_0017'
branch_labels = None
depends_on = None


def upgrade():
    dates = lambda: [sa.Column('created_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now())]
    op.create_table('audit_logs',sa.Column('id',sa.Uuid(),primary_key=True),sa.Column('school_id',sa.Uuid(),sa.ForeignKey('schools.id',ondelete='SET NULL'),nullable=True),sa.Column('school_code',sa.String(40),nullable=False),sa.Column('actor',sa.String(254),nullable=False),sa.Column('role',sa.String(40),nullable=False),sa.Column('module',sa.String(60),nullable=False),sa.Column('action',sa.String(24),nullable=False),sa.Column('summary',sa.String(500),nullable=False),*dates())
    op.create_index('ix_audit_school_time','audit_logs',['school_id','created_at'])
    op.create_table('teacher_attendance',sa.Column('id',sa.Uuid(),primary_key=True),sa.Column('school_id',sa.Uuid(),sa.ForeignKey('schools.id',ondelete='CASCADE'),nullable=False),sa.Column('teacher_id',sa.Uuid(),sa.ForeignKey('teachers.id',ondelete='CASCADE'),nullable=False),sa.Column('attendance_date',sa.Date(),nullable=False),sa.Column('status',sa.String(12),nullable=False),*dates(),sa.UniqueConstraint('school_id','teacher_id','attendance_date',name='uq_teacher_attendance_date'),sa.CheckConstraint("status IN ('PRESENT','ABSENT','LATE','HALFDAY')",name='ck_teacher_attendance_status'))


def downgrade():
    op.drop_table('teacher_attendance')
    op.drop_table('audit_logs')
