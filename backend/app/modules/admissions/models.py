import enum
import uuid
from datetime import date

from sqlalchemy import Date, Enum, ForeignKey, String, UniqueConstraint, JSON, Numeric, CheckConstraint
from decimal import Decimal
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.base_model import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Gender(str, enum.Enum):
    MALE = "MALE"
    FEMALE = "FEMALE"
    OTHER = "OTHER"


class StudentStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class Student(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "students"
    __table_args__ = (
        UniqueConstraint('school_id', 'admission_no', name='uq_student_school_admission'),
    )
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), index=True)
    admission_no: Mapped[str] = mapped_column(String(40))
    full_name: Mapped[str] = mapped_column(String(160))
    gender: Mapped[Gender | None] = mapped_column(Enum(Gender), nullable=True)
    dob: Mapped[date | None] = mapped_column(Date, nullable=True)
    guardian_name: Mapped[str] = mapped_column(String(160))
    guardian_phone: Mapped[str] = mapped_column(String(30))
    admission_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('admission_applications.id', ondelete='RESTRICT', use_alter=True), unique=True)
    profile_data: Mapped[dict] = mapped_column(JSON, default=dict, server_default='{}')


class StudentResult(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = 'student_results'
    __table_args__ = (
        UniqueConstraint('school_id', 'enrollment_id', 'subject_id', 'assessment_name', name='uq_student_result_assessment'),
        CheckConstraint('maximum_marks > 0 AND marks_obtained >= 0 AND marks_obtained <= maximum_marks', name='ck_student_result_marks'),
    )
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('schools.id', ondelete='CASCADE'), index=True)
    enrollment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('student_enrollments.id', ondelete='CASCADE'), index=True)
    subject_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('subjects.id', ondelete='RESTRICT'))
    assessment_name: Mapped[str] = mapped_column(String(80))
    marks_obtained: Mapped[Decimal] = mapped_column(Numeric(7, 2))
    maximum_marks: Mapped[Decimal] = mapped_column(Numeric(7, 2))
    remarks: Mapped[str] = mapped_column(String(1000), default='', server_default='')


class AdmissionStatus(str, enum.Enum):
    PENDING = 'PENDING'
    APPROVED = 'APPROVED'
    REJECTED = 'REJECTED'
    FINAL_ENROLLED = 'FINAL_ENROLLED'


class AdmissionApplication(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "admission_applications"
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), index=True)
    full_name: Mapped[str] = mapped_column(String(160))
    guardian_name: Mapped[str] = mapped_column(String(160))
    guardian_phone: Mapped[str] = mapped_column(String(30))
    status: Mapped[AdmissionStatus] = mapped_column(Enum(AdmissionStatus,native_enum=False,create_constraint=True,name='admission_status',length=20),default=AdmissionStatus.PENDING)
    target_class_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('classes.id', ondelete='RESTRICT'), nullable=True)

    @property
    def student_name(self) -> str:
        return self.full_name
    documents_checked: Mapped[bool] = mapped_column(default=False)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    student_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("students.id", ondelete="RESTRICT"), unique=True)
