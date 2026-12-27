import enum
import uuid
from datetime import date

from sqlalchemy import Date, Enum, ForeignKey, Integer, String, UniqueConstraint, JSON, Index, text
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
        Index('uq_student_roll_with_section', 'school_id', 'academic_session_id', 'class_id', 'section_id', 'roll_no', unique=True, postgresql_where=text('section_id IS NOT NULL')),
        Index('uq_student_roll_without_section', 'school_id', 'academic_session_id', 'class_id', 'roll_no', unique=True, postgresql_where=text('section_id IS NULL')),
    )
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), index=True)
    admission_no: Mapped[str] = mapped_column(String(40))
    full_name: Mapped[str] = mapped_column(String(160))
    gender: Mapped[Gender] = mapped_column(Enum(Gender))
    dob: Mapped[date] = mapped_column(Date)
    guardian_name: Mapped[str] = mapped_column(String(160))
    guardian_phone: Mapped[str] = mapped_column(String(30))
    academic_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("academic_sessions.id", ondelete="RESTRICT"), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("classes.id", ondelete="RESTRICT"), index=True)
    section_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sections.id", ondelete="RESTRICT"), nullable=True, index=True)
    admission_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('admission_applications.id', ondelete='RESTRICT', use_alter=True), unique=True)
    roll_no: Mapped[int] = mapped_column(Integer)
    status: Mapped[StudentStatus] = mapped_column(Enum(StudentStatus), default=StudentStatus.ACTIVE)


class AdmissionApplication(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "admission_applications"
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), index=True)
    full_name: Mapped[str] = mapped_column(String(160))
    guardian_name: Mapped[str] = mapped_column(String(160))
    guardian_phone: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), default="ENQUIRY")
    target_class_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('classes.id', ondelete='RESTRICT'), nullable=True)

    @property
    def student_name(self) -> str:
        return self.full_name
    documents_checked: Mapped[bool] = mapped_column(default=False)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    student_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("students.id", ondelete="RESTRICT"), unique=True)
