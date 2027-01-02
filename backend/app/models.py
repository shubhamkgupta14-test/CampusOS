"""Import every model once so Alembic and metadata see all vertical slices."""

from app.modules.migration.models import MigrationBatch
from app.modules.uploads.models import UploadedDocument
from app.modules.certificates.models import Certificate
from app.modules.audit.models import AuditLog
from app.modules.attendance.models import TeacherAttendance
from app.modules.events.models import SchoolEvent
from app.modules.admissions.models import Student, AdmissionApplication, StudentResult
from app.modules.attendance.models import StudentAttendance
from app.modules.enrollments.models import StudentEnrollment, PromotionAction, ClassMonitor
from app.modules.fees.models import FeeComponent, FeePayment, FeePaymentAllocation
from app.modules.auth.models import Role, User
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject, ClassSubject
from app.modules.root.models import Bundle, Module, School, SchoolModule
from app.modules.users.models import Teacher, TeacherDocument
from app.modules.timetable.models import TimetableSlot, TimetablePlan
from app.modules.documents.models import StudentDocument

__all__ = ["MigrationBatch", "UploadedDocument", "ClassSubject", "Certificate",
    "AuditLog", "TeacherAttendance",
    "SchoolEvent",
    "AcademicSession", "Bundle", "Module", "Role", "School", "SchoolClass", "SchoolModule",
    "Section", "Student", "AdmissionApplication", "StudentAttendance", "StudentEnrollment", "PromotionAction", "ClassMonitor", "Subject", "Teacher", "User", "FeeComponent", "FeePayment", "FeePaymentAllocation",
    "StudentResult",
    "TimetableSlot",
    "TimetablePlan",
    "StudentDocument",
    "TeacherDocument",
]
