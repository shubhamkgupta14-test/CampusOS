import uuid
from decimal import Decimal
from sqlalchemy import Numeric, CheckConstraint, ForeignKey, Integer, String, UniqueConstraint, Index, text, Enum
from sqlalchemy.orm import Mapped, mapped_column
from app.shared.base_model import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.modules.admissions.models import StudentStatus

class StudentEnrollment(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = 'student_enrollments'
    __table_args__ = (
        UniqueConstraint('school_id', 'student_id', 'academic_session_id', name='uq_enrollment_student_session'),
        CheckConstraint('opening_balance >= 0', name='ck_enrollment_opening_balance'),
        Index('uq_enrollment_roll_with_section', 'school_id', 'academic_session_id', 'class_id', 'section_id', 'roll_no', unique=True, postgresql_where=text('section_id IS NOT NULL')),
        Index('uq_enrollment_roll_without_section', 'school_id', 'academic_session_id', 'class_id', 'roll_no', unique=True, postgresql_where=text('section_id IS NULL')),
    )
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('schools.id', ondelete='CASCADE'), index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('students.id', ondelete='CASCADE'), index=True)
    academic_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('academic_sessions.id', ondelete='RESTRICT'), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('classes.id', ondelete='RESTRICT'), index=True)
    section_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('sections.id', ondelete='RESTRICT'), nullable=True, index=True)
    opening_balance: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0, server_default="0")
    roll_no: Mapped[int] = mapped_column(Integer)
    status: Mapped[StudentStatus] = mapped_column(Enum(StudentStatus), default=StudentStatus.ACTIVE)
    remarks: Mapped[str] = mapped_column(String(1000), default='', server_default='')

class PromotionAction(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = 'student_promotion_actions'
    __table_args__ = (UniqueConstraint('school_id', 'source_enrollment_id', name='uq_promotion_source_once'),)
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('schools.id', ondelete='CASCADE'), index=True)
    batch_id: Mapped[uuid.UUID] = mapped_column(index=True)
    source_enrollment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('student_enrollments.id', ondelete='CASCADE'))
    to_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('academic_sessions.id', ondelete='RESTRICT'))
    target_enrollment_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('student_enrollments.id', ondelete='SET NULL'), nullable=True)
    action: Mapped[str] = mapped_column(String(12))

class ClassMonitor(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = 'class_monitors'
    __table_args__ = (
        Index('uq_monitor_section', 'school_id', 'academic_session_id', 'class_id', 'section_id', unique=True, postgresql_where=text('section_id IS NOT NULL')),
        Index('uq_monitor_no_section', 'school_id', 'academic_session_id', 'class_id', unique=True, postgresql_where=text('section_id IS NULL')),
    )
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('schools.id', ondelete='CASCADE'), index=True)
    academic_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('academic_sessions.id', ondelete='RESTRICT'))
    class_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('classes.id', ondelete='RESTRICT'))
    section_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('sections.id', ondelete='RESTRICT'), nullable=True)
    enrollment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('student_enrollments.id', ondelete='CASCADE'))
