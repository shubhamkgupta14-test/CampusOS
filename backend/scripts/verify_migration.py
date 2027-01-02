"""Live PostgreSQL/API migration acceptance checks in disposable isolated schools."""

import asyncio
import csv
import io
import uuid
from datetime import date
from decimal import Decimal

import httpx
from openpyxl import Workbook
from sqlalchemy import delete, select, func
from app import models  # noqa: F401
from app.main import app
from app.core.db import SessionLocal, engine
from app.core.security import create_access_token, hash_password
from app.modules.root.models import School, SchoolModule
from app.modules.auth.models import User, Role
from app.modules.core_setup.models import (
    AcademicSession,
    Section,
    Subject,
    ClassSubject,
)
from app.modules.admissions.models import Student, AdmissionApplication
from app.modules.enrollments.models import StudentEnrollment
from app.modules.users.models import Teacher
from app.modules.audit.models import AuditLog
from app.modules.migration.models import MigrationBatch
from app.modules.migration.layout import LAYOUTS
from app.modules.migration import service


def workbook_bytes():
    book = Workbook()
    book.remove(book.active)
    for entity, layout in LAYOUTS.items():
        sheet = book.create_sheet(layout.sheet)
        sheet.append(layout.headers)
        sheet.append(layout.example)
        if entity == "classes":
            sheet.append(("5", "B", "Room 102", 40))
        if entity == "students":
            sheet.append(
                (
                    "LEGACY-S-002",
                    "Ananya Rao",
                    "FEMALE",
                    "2015-06-12",
                    "5",
                    "B",
                    1,
                    "Parent Rao",
                    "9998887776",
                    "0",
                    "School Road",
                    "Parent Rao",
                    "9998887776",
                )
            )
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


def student_csv(reference, roll=2, invalid=False):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(LAYOUTS["students"].headers)
    base = dict(zip(LAYOUTS["students"].headers, LAYOUTS["students"].example))
    base.update(
        student_reference=reference, register_number=roll, opening_balance="75.25"
    )
    writer.writerow([base[key] for key in LAYOUTS["students"].headers])
    if invalid:
        base.update(
            student_reference="BAD-CLASS", class_title="Missing", register_number=50
        )
        writer.writerow([base[key] for key in LAYOUTS["students"].headers])
    return output.getvalue().encode()


async def main():
    school_id, foreign_id, session_id, next_id, root_id = [
        uuid.uuid4() for _ in range(5)
    ]
    headers = {}
    created = False
    try:
        async with SessionLocal() as db:
            for sid in [school_id, foreign_id]:
                db.add(
                    School(
                        id=sid,
                        school_code="IMP-" + sid.hex[:12].upper(),
                        name="Isolated migration verification",
                        bundle_code="BASIC",
                        theme_config={},
                    )
                )
            await db.flush()
            db.add_all(
                [
                    SchoolModule(school_id=sid, module_code=code)
                    for sid in [school_id, foreign_id]
                    for code in ["CORE_SETUP", "SIS", "FEES_BASIC", "CERTIFICATES"]
                ]
            )
            year = date.today().year
            db.add_all(
                [
                    AcademicSession(
                        id=session_id,
                        school_id=school_id,
                        name=f"{year} migration",
                        start_date=date(year, 1, 1),
                        end_date=date(year, 12, 31),
                        is_active=True,
                    ),
                    AcademicSession(
                        id=next_id,
                        school_id=school_id,
                        name=f"{year+1} next",
                        start_date=date(year + 1, 1, 1),
                        end_date=date(year + 1, 12, 31),
                        is_active=False,
                    ),
                ]
            )
            password_hash = hash_password(uuid.uuid4().hex)
            for role in [
                "GLOBAL_ADMIN",
                "CLASS_TEACHER",
                "OFFICE_CLERK",
                "FEE_COLLECTOR",
                "ACADEMIC_CONTROLLER",
                "VIEWER",
                "ROOT",
                "FOREIGN",
            ]:
                role_code = "GLOBAL_ADMIN" if role == "FOREIGN" else role
                uid = root_id if role == "ROOT" else uuid.uuid4()
                sid = (
                    None
                    if role == "ROOT"
                    else foreign_id
                    if role == "FOREIGN"
                    else school_id
                )
                db.add(
                    User(
                        id=uid,
                        school_id=sid,
                        email=f"{uid.hex}@migration.example",
                        full_name="Isolated " + role,
                        password_hash=password_hash,
                        must_set_password=False,
                        mfa_enabled=True,
                        roles=[await db.get(Role, role_code)],
                    )
                )
                headers[role] = {
                    "Authorization": "Bearer "
                    + create_access_token(
                        user_id=str(uid),
                        role=role_code,
                        school_id=str(sid) if sid else None,
                    )
                }
            await db.commit()
            created = True
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(
            transport=transport, base_url="https://migration.invalid"
        ) as client:

            async def call(method, path, role="GLOBAL_ADMIN", status=200, **kwargs):
                response = await client.request(
                    method, "/api/v1" + path, headers=headers[role], **kwargs
                )
                assert response.status_code == status, (
                    path,
                    role,
                    response.status_code,
                    response.text[:300],
                )
                return response

            raw = workbook_bytes()
            files = {
                "workbook": (
                    "legacy.xlsx",
                    raw,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            }
            common = {"academic_session_id": str(session_id)}
            for role in [
                "CLASS_TEACHER",
                "OFFICE_CLERK",
                "FEE_COLLECTOR",
                "ACADEMIC_CONTROLLER",
                "VIEWER",
                "ROOT",
            ]:
                for method, path in [
                    ("GET", "/migration/template"),
                    ("POST", "/migration/validate"),
                    ("POST", "/migration/commit"),
                ]:
                    await call(method, path, role, 403)
            assert (await call("GET", "/migration/template")).content.startswith(b"PK")
            await call(
                "POST", "/migration/validate", "FOREIGN", 404, data=common, files=files
            )
            report = (
                await call("POST", "/migration/validate", data=common, files=files)
            ).json()
            assert report["valid_count"] == 6 and report["error_count"] == 0
            async with SessionLocal() as db:
                assert not await db.scalar(
                    select(func.count())
                    .select_from(Student)
                    .where(Student.school_id == school_id)
                )
            request_id = uuid.uuid4()
            payload = {
                **common,
                "request_id": str(request_id),
                "validation_key": report["validation_key"],
                "skip_invalid": "false",
            }
            await call(
                "POST",
                "/migration/commit",
                status=409,
                data={**payload, "validation_key": "wrong"},
                files=files,
            )
            results = await asyncio.gather(
                *[
                    call("POST", "/migration/commit", data=payload, files=files)
                    for _ in range(2)
                ]
            )
            assert {response.json()["replayed"] for response in results} == {
                True,
                False,
            }
            async with SessionLocal() as db:
                assert (
                    await db.scalar(
                        select(func.count())
                        .select_from(MigrationBatch)
                        .where(MigrationBatch.school_id == school_id)
                    )
                    == 1
                )
                logs = (
                    await db.scalars(
                        select(AuditLog).where(AuditLog.school_id == school_id)
                    )
                ).all()
                assert len(logs) == 1 and logs[0].action == "BULK_MIGRATION_COMPLETED"
                students = (
                    await db.scalars(
                        select(Student).where(Student.school_id == school_id)
                    )
                ).all()
                assert len(students) == 2 and all(
                    row.admission_id is None for row in students
                )
                assert not await db.scalar(
                    select(func.count())
                    .select_from(AdmissionApplication)
                    .where(AdmissionApplication.school_id == school_id)
                )
                enrollment = await db.scalar(
                    select(StudentEnrollment)
                    .join(Student)
                    .where(
                        Student.school_id == school_id,
                        Student.admission_no == "LEGACY-S-001",
                    )
                )
                assert (
                    enrollment.status.value == "ACTIVE"
                    and enrollment.opening_balance == Decimal("1250")
                )
                student_id, enrollment_id, class_id = (
                    enrollment.student_id,
                    enrollment.id,
                    enrollment.class_id,
                )
                assert (
                    await db.scalar(
                        select(func.count())
                        .select_from(ClassSubject)
                        .where(ClassSubject.school_id == school_id)
                    )
                    == 1
                )
                assert (
                    await db.scalar(
                        select(Teacher).where(Teacher.school_id == school_id)
                    )
                ).profile_data["qualifications"] == "B.Ed."
                assert set(
                    (
                        await db.scalars(
                            select(Section.room_label).where(
                                Section.school_id == school_id
                            )
                        )
                    ).all()
                ) == {"Room 101", "Room 102"}
                assert (
                    await db.scalar(
                        select(Subject).where(Subject.school_id == school_id)
                    )
                ).category == "CORE"
            await call(
                "POST",
                "/migration/commit",
                status=422,
                data={**payload, "request_id": str(uuid.uuid4())},
                files=files,
            )
            await call(
                "POST",
                "/migration/commit",
                status=409,
                data={**payload, "skip_invalid": "true"},
                files=files,
            )

            details = (
                await call(
                    "GET",
                    f"/school/setup/classes/{class_id}/details?section_id={enrollment.section_id}",
                )
            ).json()
            assert details["room_label"] == "Room 101" and details["seat_limit"] == 40

            async def ledger():
                rows = (
                    await call(
                        "GET", f"/school/fees/register?academic_session_id={session_id}"
                    )
                ).json()
                return next(row for row in rows if row["student_id"] == str(student_id))

            row = await ledger()
            assert (
                row["previous_due"] == "1250.00"
                and row["enrollment_due"] == "1250.00"
                and row["session_fees"] == "0.00"
            )
            no_dues = await call(
                "POST",
                "/school/certificates",
                status=409,
                json={
                    "request_id": str(uuid.uuid4()),
                    "recipient_type": "STUDENT",
                    "student_id": str(student_id),
                    "academic_session_id": str(session_id),
                    "certificate_type": "NO_DUES",
                },
            )
            assert no_dues.json()["detail"]["code"] == "NO_DUES_PENDING_FEES"
            payment = {
                "request_id": str(uuid.uuid4()),
                "enrollment_id": str(enrollment_id),
                "opening_amount": "250.25",
                "mode": "CASH",
            }
            receipt = (
                await call(
                    "POST", "/school/fees/payments", "FEE_COLLECTOR", 201, json=payment
                )
            ).json()
            assert (
                receipt["lines"][0]["kind"] == "OPENING"
                and receipt["amount"] == "250.25"
            )
            assert (
                await call(
                    "POST", "/school/fees/payments", "FEE_COLLECTOR", 201, json=payment
                )
            ).json()["id"] == receipt["id"]
            row = await ledger()
            assert row["opening_due"] == "999.75" and row["session_due"] == "0.00"
            await call(
                "POST",
                "/school/fees/components",
                status=201,
                json={
                    "academic_session_id": str(session_id),
                    "class_id": str(class_id),
                    "name": "Tuition",
                    "kind": "MONTHLY",
                    "amount": "150",
                },
            )
            row = await ledger()
            assert row["session_fees"] == "1800.00" and row["due"] == "2799.75"
            dashboard = (await call("GET", "/school/dashboard")).json()
            assert Decimal(dashboard["fees"]["annual"]["due"]) == Decimal("4599.75")
            assert Decimal(dashboard["fees"]["annual"]["collected"]) == Decimal(
                "250.25"
            )

            async with SessionLocal() as db:
                current = await db.get(StudentEnrollment, enrollment_id)
                db.add(
                    StudentEnrollment(
                        school_id=school_id,
                        student_id=student_id,
                        academic_session_id=next_id,
                        class_id=class_id,
                        section_id=current.section_id,
                        roll_no=1,
                    )
                )
                await db.commit()
            future = (
                await call(
                    "GET", f"/school/fees/register?academic_session_id={next_id}"
                )
            ).json()
            carried = next(
                item for item in future if item["student_id"] == str(student_id)
            )
            assert (
                carried["previous_due"] == "2799.75"
                and carried["opening_due"] == "0.00"
                and carried["enrollment_due"] == "0.00"
            )

            await call(
                "POST",
                "/school/fees/payments",
                "FEE_COLLECTOR",
                400,
                json={
                    **payment,
                    "request_id": str(uuid.uuid4()),
                    "opening_amount": "1000",
                },
            )
            csv_files = {
                "students": (
                    "students.csv",
                    student_csv("LEGACY-S-003", invalid=True),
                    "text/csv",
                )
            }
            preview = (
                await call("POST", "/migration/validate", data=common, files=csv_files)
            ).json()
            assert preview["valid_count"] == 1 and preview["invalid_count"] == 1
            skip_payload = {
                **common,
                "request_id": str(uuid.uuid4()),
                "validation_key": preview["validation_key"],
                "skip_invalid": "false",
            }
            await call(
                "POST",
                "/migration/commit",
                status=422,
                data=skip_payload,
                files=csv_files,
            )
            result = (
                await call(
                    "POST",
                    "/migration/commit",
                    data={**skip_payload, "skip_invalid": "true"},
                    files=csv_files,
                )
            ).json()
            assert (
                result["imported"]["students"] == 1
                and result["skipped"] == 1
                and result["opening_total"] == "75.25"
            )
            blocked_files = {
                "students": (
                    "students.csv",
                    student_csv("MODULE-BLOCKED", roll=3),
                    "text/csv",
                )
            }
            blocked_preview = (
                await call(
                    "POST", "/migration/validate", data=common, files=blocked_files
                )
            ).json()
            for module in ["CORE_SETUP", "SIS", "FEES_BASIC"]:
                async with SessionLocal() as db:
                    await db.execute(
                        delete(SchoolModule).where(
                            SchoolModule.school_id == school_id,
                            SchoolModule.module_code == module,
                        )
                    )
                    await db.commit()
                try:
                    await call(
                        "POST",
                        "/migration/commit",
                        status=403,
                        data={
                            **common,
                            "request_id": str(uuid.uuid4()),
                            "validation_key": blocked_preview["validation_key"],
                        },
                        files=blocked_files,
                    )
                finally:
                    async with SessionLocal() as db:
                        db.add(SchoolModule(school_id=school_id, module_code=module))
                        await db.commit()
            rollback_files = {
                "students": (
                    "students.csv",
                    student_csv("ROLLBACK-STUDENT", roll=3),
                    "text/csv",
                )
            }
            preview = (
                await call(
                    "POST", "/migration/validate", data=common, files=rollback_files
                )
            ).json()
            old_audit = service.audit

            def fail_audit(*args, **kwargs):
                raise RuntimeError("Injected unexpected failure")

            service.audit = fail_audit
            try:
                await call(
                    "POST",
                    "/migration/commit",
                    status=500,
                    data={
                        **common,
                        "request_id": str(uuid.uuid4()),
                        "validation_key": preview["validation_key"],
                    },
                    files=rollback_files,
                )
            finally:
                service.audit = old_audit
            async with SessionLocal() as db:
                assert not await db.scalar(
                    select(Student.id).where(
                        Student.school_id == school_id,
                        Student.admission_no == "ROLLBACK-STUDENT",
                    )
                )
                assert (
                    await db.scalar(
                        select(func.count())
                        .select_from(MigrationBatch)
                        .where(MigrationBatch.school_id == school_id)
                    )
                    == 2
                )
                assert (
                    await db.scalar(
                        select(func.count())
                        .select_from(AuditLog)
                        .where(
                            AuditLog.school_id == school_id,
                            AuditLog.action == "BULK_MIGRATION_COMPLETED",
                        )
                    )
                    == 2
                )
            print(
                "PASS: migration templates, all-role boundaries, cross-school session rejection, dry-run/no writes, class/section dependencies, direct active enrollments, legacy IDs, opening dues/receipts/No Dues, concurrent idempotent commit, stale validation, explicit skip and full rollback."
            )
    finally:
        if created:
            async with SessionLocal() as db:
                await db.execute(
                    delete(School).where(School.id.in_([school_id, foreign_id]))
                )
                await db.execute(
                    delete(AuditLog).where(
                        AuditLog.school_code.in_(
                            [
                                "IMP-" + sid.hex[:12].upper()
                                for sid in [school_id, foreign_id]
                            ]
                        )
                    )
                )
                await db.execute(delete(User).where(User.id == root_id))
                await db.commit()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
