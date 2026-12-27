"""Basic fee components, payments and allocations."""
from alembic import op
import sqlalchemy as sa
revision = '20261227_0011'
down_revision = '20261227_0010'
branch_labels = None
depends_on = None

def base_columns(timestamps=True):
    result = [sa.Column('id', sa.Uuid(), primary_key=True), sa.Column('school_id', sa.Uuid(), sa.ForeignKey('schools.id', ondelete='CASCADE'), nullable=False, index=True)]
    if timestamps:
        result += [sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)]
    return result

def upgrade():
    op.create_table('fee_components', *base_columns(),
        sa.Column('academic_session_id', sa.Uuid(), sa.ForeignKey('academic_sessions.id', ondelete='RESTRICT'), nullable=False, index=True),
        sa.Column('class_id', sa.Uuid(), sa.ForeignKey('classes.id', ondelete='RESTRICT'), nullable=False, index=True),
        sa.Column('name', sa.String(100), nullable=False), sa.Column('kind', sa.String(10), nullable=False), sa.Column('amount', sa.Numeric(12, 2), nullable=False),
        sa.UniqueConstraint('school_id', 'academic_session_id', 'class_id', 'name', name='uq_fee_component_name'),
        sa.CheckConstraint("kind IN ('MONTHLY', 'OTHER')", name='ck_fee_component_kind'), sa.CheckConstraint('amount > 0', name='ck_fee_component_amount'))
    op.create_index('uq_fee_monthly_component', 'fee_components', ['school_id', 'academic_session_id', 'class_id'], unique=True, postgresql_where=sa.text("kind = 'MONTHLY'"))
    op.create_table('fee_payments', *base_columns(),
        sa.Column('student_id', sa.Uuid(), sa.ForeignKey('students.id', ondelete='RESTRICT'), nullable=False, index=True),
        sa.Column('enrollment_id', sa.Uuid(), sa.ForeignKey('student_enrollments.id', ondelete='RESTRICT'), nullable=False, index=True),
        sa.Column('request_id', sa.Uuid(), nullable=False), sa.Column('request_data', sa.JSON(), nullable=False),
        sa.Column('amount', sa.Numeric(12, 2), nullable=False), sa.Column('mode', sa.String(20), nullable=False), sa.Column('reference_no', sa.String(120)),
        sa.Column('receipt_sequence', sa.Integer(), nullable=False), sa.Column('receipt_no', sa.String(80), nullable=False),
        sa.Column('snapshot', sa.JSON(), nullable=False), sa.Column('paid_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('collected_by', sa.Uuid(), sa.ForeignKey('users.id', ondelete='SET NULL')),
        sa.UniqueConstraint('school_id', 'request_id', name='uq_fee_payment_request'), sa.UniqueConstraint('school_id', 'receipt_sequence', name='uq_fee_receipt_sequence'), sa.UniqueConstraint('school_id', 'receipt_no', name='uq_fee_receipt_no'),
        sa.CheckConstraint('amount > 0', name='ck_fee_payment_amount'), sa.CheckConstraint("mode IN ('CASH', 'UPI_MANUAL', 'BANK_TRANSFER', 'CHEQUE')", name='ck_fee_payment_mode'))
    op.create_table('fee_payment_allocations', *base_columns(timestamps=False),
        sa.Column('payment_id', sa.Uuid(), sa.ForeignKey('fee_payments.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('component_id', sa.Uuid(), sa.ForeignKey('fee_components.id', ondelete='RESTRICT'), nullable=False, index=True),
        sa.Column('month_key', sa.String(7)), sa.Column('amount', sa.Numeric(12, 2), nullable=False), sa.CheckConstraint('amount > 0', name='ck_fee_allocation_amount'))

def downgrade():
    op.drop_table('fee_payment_allocations')
    op.drop_table('fee_payments')
    op.drop_table('fee_components')
