from app.modules.migration.router import router as migration_router
from app.core.request_security import RequestSecurity
from app.modules.uploads.router import router as uploads_router
from app.modules.certificates.router import router as certificates_router
from app.modules.core_setup.class_subjects import router as class_subjects_router
from app.modules.core_setup.overview import router as overview_router
from app.modules.audit import service as audit_service  # noqa: F401
from app.modules.audit.router import router as audit_router
from app.modules.data_explorer.router import router as explorer_router
from app.modules.attendance.teachers import router as teacher_attendance_router
from app.modules.attendance.history import router as attendance_history_router
from app.modules.events.router import router as events_router
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import get_settings
from app.core.db import engine
from app.modules.admissions.router import router as admissions_router
from app.modules.admissions.applications import router as applications_router
from app.modules.auth.router import router as auth_router
from app.modules.core_setup.router import router as setup_router
from app.modules.root.router import router as root_router
from app.modules.profile.router import router as profile_router
from app.modules.school_settings.router import router as settings_router
from app.modules.users.router import router as teachers_router
from app.modules.attendance.router import router as attendance_router
from app.modules.enrollments.router import router as enrollments_router
from app.modules.enrollments.tools import router as enrollment_tools_router
from app.modules.fees.router import router as fees_router
from app.modules.admissions.records import router as student_records_router
from app.modules.timetable.router import router as timetable_router
from app.modules.documents.router import router as documents_router
from app.modules.users.documents import router as teacher_documents_router
from app.modules.core_setup.dashboard import router as dashboard_router
from app.modules.users.accounts import router as accounts_router, school_router as school_context_router

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(title="CampusOS API", version="0.1.0", lifespan=lifespan)
app.include_router(migration_router, prefix='/api/v1')
app.include_router(uploads_router, prefix='/api/v1')
app.include_router(certificates_router, prefix='/api/v1')
app.include_router(audit_router, prefix='/api/v1')
app.include_router(explorer_router, prefix='/api/v1')
app.include_router(teacher_attendance_router, prefix='/api/v1')
app.include_router(attendance_history_router, prefix='/api/v1')
app.include_router(class_subjects_router, prefix='/api/v1')
app.include_router(overview_router, prefix='/api/v1')
app.include_router(events_router, prefix='/api/v1')
app.include_router(applications_router, prefix='/api/v1')
app.include_router(enrollments_router, prefix='/api/v1')
app.include_router(enrollment_tools_router, prefix='/api/v1')
app.include_router(fees_router, prefix='/api/v1')
app.include_router(student_records_router, prefix='/api/v1')
app.include_router(timetable_router, prefix='/api/v1')
app.include_router(documents_router, prefix='/api/v1')
app.include_router(teacher_documents_router, prefix='/api/v1')
app.include_router(dashboard_router, prefix='/api/v1')
app.include_router(accounts_router, prefix='/api/v1')
app.include_router(school_context_router, prefix='/api/v1')
app.add_middleware(RequestSecurity)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for api_router in (auth_router, root_router, settings_router, setup_router, teachers_router, admissions_router, profile_router, attendance_router):
    app.include_router(api_router, prefix="/api/v1")


@app.get("/api/v1/config/public", tags=["Public"])
async def public_config() -> dict[str, str | bool]:
    dev_prefill_enabled = (
        settings.app_env == "development"
        and settings.dev_fixed_password_enabled
        and settings.dev_auto_prefill_password
    )
    return {
        "app_env": settings.app_env,
        "dev_auto_prefill_password": dev_prefill_enabled,
        "show_root_login_link": settings.show_root_login_link_on_school_login,
        "dev_fixed_password": settings.dev_fixed_password if dev_prefill_enabled else "",
    }


@app.get("/health", tags=["Operations"])
async def health() -> dict[str, str]:
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
    return {"status": "ok"}
