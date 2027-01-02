import enum
import uuid
from datetime import date

from sqlalchemy import Date, Enum, ForeignKey, String, CheckConstraint, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.base_model import Base, TimestampMixin, UUIDPrimaryKeyMixin


class AttendanceStatus(str, enum.Enum):
    PRESENT = "PRESENT"
    ABSENT = "ABSENT"
    LATE = "LATE"
    LEAVE = "LEAVE"
    HALFDAY = "HALFDAY"


class StudentAttendance(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "student_attendance"
    __table_args__ = (UniqueConstraint("school_id", "student_id", "attendance_date", name="uq_attendance_student_date"),)
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), index=True)
    academic_session_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("academic_sessions.id", ondelete="CASCADE"), index=True)
    class_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("classes.id", ondelete="CASCADE"), index=True)
    section_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("sections.id", ondelete="CASCADE"), nullable=True, index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), index=True)
    update_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    attendance_date: Mapped[date] = mapped_column(Date, index=True)
    status: Mapped[AttendanceStatus] = mapped_column(Enum(AttendanceStatus))
    remarks: Mapped[str | None] = mapped_column(String(300), nullable=True)


class TeacherAttendance(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = 'teacher_attendance'
    __table_args__ = (UniqueConstraint('school_id','teacher_id','attendance_date',name='uq_teacher_attendance_date'), CheckConstraint("status IN ('PRESENT','ABSENT','LATE','HALFDAY')",name='ck_teacher_attendance_status'))
    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('schools.id',ondelete='CASCADE'))
    teacher_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('teachers.id',ondelete='CASCADE'))
    update_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    attendance_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(12))
