from app.core.permissions import STAFF_ROLES
import asyncio

from sqlalchemy import delete, insert, select

from app import models  # noqa: F401
from app.core.config import get_settings
from app.core.db import SessionLocal
from app.core.security import hash_password
from app.modules.auth.models import Role, User
from app.modules.root.models import Bundle, Module, bundle_modules

MODULES = {
    "CORE_SETUP": ("Core Setup", False), "ADMISSIONS": ("Admissions", False),
    "SIS": ("Student Information", False), "ATTENDANCE": ("Attendance", False),
    "FEES_BASIC": ("Basic Fees", False), "CERTIFICATES": ("Certificates", False),
    "PORTALS": ("Portals", False), "FEES_ONLINE": ("Online Fees", False),
    "TIMETABLE": ("Timetable", False), "HOMEWORK": ("Homework", False),
    "EXAMS": ("Exams", False), "NOTIFICATIONS": ("Notifications", False),
    "LMS": ("Learning Management", False), "HR_PAYROLL": ("HR and Payroll", False),
    "ACCOUNTING": ("Accounting", False), "ANALYTICS": ("Analytics", False),
    "AUDIT_LOGS": ("Audit Logs", False), "MULTI_BRANCH": ("Multi Branch", False),
    "LIBRARY": ("Library", True), "TRANSPORT": ("Transport", True),
    "HOSTEL": ("Hostel and Mess", True), "CLINIC": ("Clinic", True),
    "INVENTORY": ("Inventory and Assets", True),
}
BASIC = {"CORE_SETUP", "ADMISSIONS", "SIS", "ATTENDANCE", "FEES_BASIC", "CERTIFICATES"}
GROWTH = BASIC | {"PORTALS", "FEES_ONLINE", "TIMETABLE", "HOMEWORK", "EXAMS", "NOTIFICATIONS"}
FULL = GROWTH | {"LMS", "HR_PAYROLL", "ACCOUNTING", "ANALYTICS", "AUDIT_LOGS", "MULTI_BRANCH"}


async def seed() -> None:
    settings = get_settings()
    async with SessionLocal() as db:
        for code, name in (("ROOT", "Platform Root"), ("GLOBAL_ADMIN", "Global Administrator"), *((role, role.replace("_", " ").title()) for role in STAFF_ROLES)):
            if not await db.get(Role, code):
                db.add(Role(code=code, name=name))
        for code, (name, is_add_on) in MODULES.items():
            if not await db.get(Module, code):
                db.add(Module(code=code, name=name, is_add_on=is_add_on))
        await db.flush()
        for code, name, module_codes in (("BASIC", "Basic", BASIC), ("GROWTH", "Growth", GROWTH), ("FULL", "Full", FULL)):
            bundle = await db.get(Bundle, code)
            if not bundle:
                bundle = Bundle(code=code, name=name)
                db.add(bundle)
                await db.flush()
            await db.execute(delete(bundle_modules).where(bundle_modules.c.bundle_code == code))
            await db.execute(
                insert(bundle_modules),
                [{"bundle_code": code, "module_code": module_code} for module_code in module_codes],
            )
        root = await db.scalar(select(User).where(User.school_id.is_(None), User.email == settings.root_email.lower()))
        if not root:
            root_role = await db.get(Role, "ROOT")
            db.add(User(
                school_id=None, email=settings.root_email.lower(), full_name="CampusOS Root",
                password_hash=hash_password(settings.root_password), must_set_password=False, roles=[root_role],
            ))
        await db.commit()


if __name__ == "__main__":
    asyncio.run(seed())
