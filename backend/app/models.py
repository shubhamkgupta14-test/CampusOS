"""Import every model once so Alembic and metadata see all vertical slices."""

from app.modules.admissions.models import Student
from app.modules.auth.models import Role, User
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject
from app.modules.root.models import Bundle, Module, School, SchoolModule
from app.modules.users.models import Teacher

__all__ = [
    "AcademicSession", "Bundle", "Module", "Role", "School", "SchoolClass", "SchoolModule",
    "Section", "Student", "Subject", "Teacher", "User",
]
