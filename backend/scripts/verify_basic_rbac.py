"""Real PostgreSQL/API checks for all Basic roles; isolated schools are removed."""

import asyncio
import calendar
import uuid
from datetime import date, timedelta

import httpx
from sqlalchemy import delete, select

from app import models  # noqa: F401
from app.core.db import SessionLocal, engine
from app.core.security import create_access_token, hash_password, decode_access_token
from app.main import app
from app.modules.auth.models import User, Role, user_roles
from app.modules.audit.models import AuditLog
from app.modules.root.models import School, SchoolModule
from app.modules.core_setup.models import (
    AcademicSession,
    SchoolClass,
    Section,
    Subject,
    ClassSubject,
)
from app.modules.admissions.models import Student, StudentResult
from app.modules.enrollments.models import StudentEnrollment
from app.modules.users.models import Teacher, teacher_subjects
from app.modules.fees.models import FeeComponent
from scripts.rbac_cases import READ_CASES, WRITE_CASES


async def main():
    ids = {
        key: uuid.uuid4()
        for key in [
            "school",
            "foreign",
            "admin",
            "other_admin",
            "session",
            "class",
            "section",
            "subject",
            "student",
            "enrollment",
            "teacher",
            "next_session",
        ]
    }
    code = f'RBAC-{ids["school"].hex[:10].upper()}'
    password = "Rbac-test-" + uuid.uuid4().hex
    today = date.today()
    try:
        async with SessionLocal() as db:
            admin_role = await db.get(Role, "GLOBAL_ADMIN")
            assert admin_role, "Run the base seed and migrations first"
            db.add_all(
                [
                    School(
                        id=ids["school"],
                        school_code=code,
                        name="RBAC isolated school",
                        bundle_code="BASIC",
                    ),
                    School(
                        id=ids["foreign"],
                        school_code=code + "-OTHER",
                        name="RBAC other school",
                        bundle_code="BASIC",
                    ),
                ]
            )
            await db.flush()
            db.add_all(
                [
                    User(
                        id=ids["admin"],
                        school_id=ids["school"],
                        full_name="Test Admin",
                        email="admin@example.com",
                        password_hash=hash_password(password),
                        must_set_password=False,
                        roles=[admin_role],
                    ),
                    User(
                        id=ids["other_admin"],
                        school_id=ids["foreign"],
                        full_name="Other Admin",
                        email="admin@example.com",
                        password_hash=hash_password(password),
                        roles=[admin_role],
                    ),
                ]
            )
            db.add(SchoolModule(school_id=ids["foreign"], module_code="CERTIFICATES"))
            db.add_all(
                [
                    SchoolModule(school_id=ids["school"], module_code=module)
                    for module in [
                        "CORE_SETUP",
                        "ADMISSIONS",
                        "SIS",
                        "ATTENDANCE",
                        "FEES_BASIC",
                        "CERTIFICATES",
                    ]
                ]
            )
            db.add(
                AcademicSession(
                    id=ids["session"],
                    school_id=ids["school"],
                    name="Test current",
                    start_date=today.replace(day=1),
                    end_date=today.replace(
                        day=calendar.monthrange(today.year, today.month)[1]
                    ),
                    is_active=True,
                )
            )
            db.add(
                AcademicSession(
                    id=ids["next_session"],
                    school_id=ids["school"],
                    name="Test next",
                    start_date=today + timedelta(days=365),
                    end_date=today + timedelta(days=395),
                )
            )
            db.add(SchoolClass(id=ids["class"], school_id=ids["school"], name="5"))
            db.add(
                Subject(
                    id=ids["subject"], school_id=ids["school"], name="Math", code="MATH"
                )
            )
            await db.flush()
            db.add(
                Section(
                    id=ids["section"],
                    school_id=ids["school"],
                    class_id=ids["class"],
                    name="A",
                )
            )
            db.add(
                Student(
                    id=ids["student"],
                    school_id=ids["school"],
                    admission_no="RBAC-S-0001",
                    full_name="Test Student",
                    profile_data={
                        "aadhaar": "123456789012",
                        "father_aadhaar": "234567890123",
                    },
                    guardian_name="Test Guardian",
                    guardian_phone="9000000000",
                )
            )
            await db.flush()
            db.add(
                StudentEnrollment(
                    id=ids["enrollment"],
                    school_id=ids["school"],
                    student_id=ids["student"],
                    academic_session_id=ids["session"],
                    class_id=ids["class"],
                    section_id=ids["section"],
                    roll_no=1,
                )
            )
            db.add(
                Teacher(
                    id=ids["teacher"],
                    school_id=ids["school"],
                    employee_code="RBAC-T-0001",
                    full_name="Test Teacher",
                    eligible_class_ids=[str(ids["class"])],
                    assigned_class_id=ids["class"],
                    assigned_section_id=ids["section"],
                )
            )
            db.add(
                ClassSubject(
                    school_id=ids["school"],
                    academic_session_id=ids["session"],
                    class_id=ids["class"],
                    subject_id=ids["subject"],
                )
            )
            db.add(
                FeeComponent(
                    school_id=ids["school"],
                    academic_session_id=ids["session"],
                    class_id=ids["class"],
                    name="Tuition",
                    kind="MONTHLY",
                    amount=150,
                )
            )
            await db.flush()
            await db.execute(
                teacher_subjects.insert().values(
                    teacher_id=ids["teacher"], subject_id=ids["subject"]
                )
            )
            await db.commit()

        def token(user_id, role, school_id=None):
            return {
                "Authorization": "Bearer "
                + create_access_token(
                    user_id=str(user_id),
                    role=role,
                    school_id=str(school_id or ids["school"]),
                )
            }

        admin = token(ids["admin"], "GLOBAL_ADMIN")
        accounts = {}
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app), base_url="http://testserver"
        ) as client:

            async def create(role, suffix=""):
                return await client.post(
                    "/api/v1/users",
                    headers=admin,
                    json=dict(
                        full_name=role,
                        email=f"{role.lower()}{suffix}@example.com",
                        role=role,
                        password=password,
                    ),
                )

            results = await asyncio.gather(
                create("CLASS_TEACHER", "one"), create("CLASS_TEACHER", "two")
            )
            assert sorted(result.status_code for result in results) == [201, 409], [
                result.text for result in results
            ]
            conflict = next(result for result in results if result.status_code == 409)
            assert conflict.json()["detail"]["code"] == "ROLE_LIMIT_REACHED"
            accounts["CLASS_TEACHER"] = next(
                result.json() for result in results if result.status_code == 201
            )
            # Roles remain fixed, including when the requested destination slot is empty.
            initial = await create("FEE_COLLECTOR")
            assert initial.status_code == 201, initial.text
            accounts["FEE_COLLECTOR"] = initial.json()

            async def reassign(candidate):
                return await client.put(
                    f'/api/v1/users/{candidate["id"]}',
                    headers=admin,
                    json={
                        **{
                            key: candidate[key]
                            for key in ["full_name", "email", "is_active"]
                        },
                        "role": "OFFICE_CLERK",
                    },
                )

            updated = await asyncio.gather(
                *(reassign(candidate) for candidate in accounts.values())
            )
            assert all(
                response.status_code == 409
                and response.json()["detail"]["code"] == "ROLE_IMMUTABLE"
                for response in updated
            ), [response.text for response in updated]
            unchanged = (await client.get("/api/v1/users", headers=admin)).json()
            assert {row["role"] for row in unchanged["users"]} == {
                "CLASS_TEACHER",
                "FEE_COLLECTOR",
            }
            assert (
                next(
                    slot
                    for slot in unchanged["slots"]
                    if slot["role"] == "OFFICE_CLERK"
                )["used"]
                == 0
            )
            assert (
                await client.get(
                    "/api/v1/school/fees/components",
                    headers=token(accounts["FEE_COLLECTOR"]["id"], "FEE_COLLECTOR"),
                )
            ).status_code == 200
            for role in [
                "CLASS_TEACHER",
                "OFFICE_CLERK",
                "FEE_COLLECTOR",
                "ACADEMIC_CONTROLLER",
                "VIEWER",
            ]:
                if role in accounts:
                    continue
                response = await create(role)
                assert response.status_code == 201, response.text
                accounts[role] = response.json()
            headers = {
                "GLOBAL_ADMIN": admin,
                **{
                    role: token(account["id"], role)
                    for role, account in accounts.items()
                },
            }
            query = dict(
                academic_session_id=str(ids["session"]),
                session_id=str(ids["session"]),
                class_id=str(ids["class"]),
                section_id=str(ids["section"]),
                attendance_date=today.isoformat(),
                admission_no="RBAC-S-0001",
            )
            for role, credentials in headers.items():
                for path, permitted in READ_CASES:
                    response = await client.get(
                        "/api/v1" + path.format(**ids),
                        headers=credentials,
                        params=query,
                    )
                    assert response.status_code == (
                        200 if role in permitted else 403
                    ), (role, path, response.status_code, response.text[:400])
                    if (
                        path == "/school/students/{student}"
                        and response.status_code == 200
                    ):
                        expected = (
                            "123456789012"
                            if role in {"GLOBAL_ADMIN", "OFFICE_CLERK"}
                            else "********9012"
                        )
                        assert response.json()["profile"]["aadhaar"] == expected, (
                            role,
                            "Aadhaar privacy",
                        )
                for method, path, permitted in WRITE_CASES:
                    if role not in permitted:
                        response = await client.request(
                            method,
                            "/api/v1" + path.format(**ids),
                            headers=credentials,
                            json={},
                        )
                        assert response.status_code == 403, (
                            role,
                            method,
                            path,
                            response.status_code,
                            response.text[:400],
                        )
                login = await client.post(
                    "/api/v1/auth/login",
                    json=dict(
                        school_code=code,
                        email="admin@example.com"
                        if role == "GLOBAL_ADMIN"
                        else accounts[role]["email"],
                        password=password,
                    ),
                )
                assert login.status_code == 200, (role, login.text)
                value = login.json()
                issued = value.get("mfa_challenge_token") or value["access_token"]
                assert decode_access_token(issued)["role"] == role
            slots = (await client.get("/api/v1/users", headers=admin)).json()["slots"]
            assert all(slot["used"] == slot["limit"] == 1 for slot in slots)
            viewer = accounts["VIEWER"]
            edit = {
                key: viewer[key] for key in ["full_name", "email", "role", "is_active"]
            }
            assert (
                await client.put(
                    f'/api/v1/users/{viewer["id"]}',
                    headers=admin,
                    json={**edit, "role": "CLASS_TEACHER"},
                )
            ).status_code == 409
            assert (
                await client.put(
                    f'/api/v1/users/{viewer["id"]}',
                    headers=admin,
                    json={**edit, "role": "GLOBAL_ADMIN"},
                )
            ).status_code == 403
            assert (
                await client.put(
                    f'/api/v1/users/{ids["admin"]}', headers=admin, json=edit
                )
            ).status_code == 403
            assert (
                await client.put(
                    f'/api/v1/users/{ids["other_admin"]}', headers=admin, json=edit
                )
            ).status_code == 404
            assert (
                await client.put(
                    f'/api/v1/users/{viewer["id"]}',
                    headers=admin,
                    json={**edit, "is_active": False},
                )
            ).status_code == 200
            assert (
                await client.get("/api/v1/school/dashboard", headers=headers["VIEWER"])
            ).status_code == 401
            duplicate = await create("VIEWER", "duplicate")
            assert (
                duplicate.status_code == 409
                and duplicate.json()["detail"]["code"] == "ROLE_LIMIT_REACHED"
            )
            assert (
                await client.put(
                    f'/api/v1/users/{viewer["id"]}', headers=admin, json=edit
                )
            ).status_code == 200
            # Reactivation does not revive a previously issued session.
            assert (await client.get('/api/v1/auth/me',headers=headers['VIEWER'])).status_code==401
            async with SessionLocal() as db:
                refreshed = await db.get(User,uuid.UUID(viewer['id']))
                headers['VIEWER']={'Authorization':'Bearer '+create_access_token(user_id=viewer['id'],role='VIEWER',school_id=str(ids['school']),session_version=refreshed.session_version)}
            for role in ["GLOBAL_ADMIN", "ROOT", "CUSTOM_ADMIN"]:
                assert (await create(role)).status_code == 403
            spoofed = token(accounts["CLASS_TEACHER"]["id"], "GLOBAL_ADMIN")
            assert (
                await client.get("/api/v1/users", headers=spoofed)
            ).status_code == 401
            event_data = dict(
                title="Calendar verification",
                start_date=today.isoformat(),
                end_date=today.isoformat(),
                is_holiday=True,
            )
            event = await client.post(
                "/api/v1/school/events",
                headers=headers["ACADEMIC_CONTROLLER"],
                json=event_data,
            )
            assert event.status_code == 201, event.text
            foreign_event = await client.post(
                "/api/v1/school/events",
                headers=token(ids["other_admin"], "GLOBAL_ADMIN", ids["foreign"]),
                json={**event_data, "title": "Other school private event"},
            )
            assert foreign_event.status_code == 201, foreign_event.text
            for credentials in headers.values():
                calendar_events = (
                    await client.get("/api/v1/school/dashboard", headers=credentials)
                ).json()["events"]
                assert any(
                    item["title"] == "Calendar verification (Holiday)"
                    for item in calendar_events
                ), calendar_events
                assert not any(
                    item["title"] == "Other school private event (Holiday)"
                    for item in calendar_events
                )
            holiday_attempt = await client.post(
                "/api/v1/school/attendance",
                headers=headers["CLASS_TEACHER"],
                json={
                    **{
                        key: query[key]
                        for key in [
                            "academic_session_id",
                            "class_id",
                            "section_id",
                            "attendance_date",
                        ]
                    },
                    "entries": [dict(student_id=str(ids["student"]), status="PRESENT")],
                },
            )
            assert holiday_attempt.status_code == 409
            edited_event = await client.put(
                "/api/v1/school/events/" + event.json()["id"],
                headers=admin,
                json={**event_data, "is_holiday": False},
            )
            assert edited_event.status_code == 200
            assert (
                await client.delete(
                    "/api/v1/school/events/" + event.json()["id"], headers=admin
                )
            ).status_code == 204
            logout = await client.post("/api/v1/auth/logout")
            assert (
                logout.status_code == 204
                and logout.content == b""
                and "Max-Age=0" in logout.headers["set-cookie"]
            )
            attendance = {
                key: query[key]
                for key in [
                    "academic_session_id",
                    "class_id",
                    "section_id",
                    "attendance_date",
                ]
            }
            assert (
                await client.post(
                    "/api/v1/school/attendance",
                    headers=headers["CLASS_TEACHER"],
                    json={
                        **attendance,
                        "entries": [
                            dict(student_id=str(ids["student"]), status="PRESENT")
                        ],
                    },
                )
            ).status_code == 200
            assert (
                await client.post(
                    "/api/v1/school/admissions",
                    headers=headers["OFFICE_CLERK"],
                    json=dict(
                        student_name="New Enquiry",
                        target_class_id=str(ids["class"]),
                        guardian_name="Guardian",
                        guardian_phone="9000000000",
                    ),
                )
            ).status_code == 201
            profile = dict(
                full_name="Updated Student",
                guardian_name="Guardian",
                guardian_phone="9000000000",
                profile={},
            )
            assert (
                await client.patch(
                    f'/api/v1/school/students/{ids["student"]}/profile',
                    headers=headers["OFFICE_CLERK"],
                    json=profile,
                )
            ).status_code == 200
            teacher_info = dict(
                assigned_class_id=str(ids["class"]),
                assigned_section_id=str(ids["section"]),
                employee_code="RBAC-T-0001",
                full_name="Updated Teacher",
                subject_ids=[str(ids["subject"])],
                eligible_class_ids=[str(ids["class"])],
                profile={"designation": "Senior Teacher"},
            )
            assert (
                await client.put(
                    f'/api/v1/school/teachers/{ids["teacher"]}',
                    headers=headers["OFFICE_CLERK"],
                    json=teacher_info,
                )
            ).status_code == 200
            assert (
                await client.put(
                    f'/api/v1/school/teachers/{ids["teacher"]}',
                    headers=headers["OFFICE_CLERK"],
                    json={**teacher_info, "subject_ids": []},
                )
            ).status_code == 403
            payment = await client.post(
                "/api/v1/school/fees/payments",
                headers=headers["FEE_COLLECTOR"],
                json=dict(
                    request_id=str(uuid.uuid4()),
                    enrollment_id=str(ids["enrollment"]),
                    tuition_amount="50",
                    mode="CASH",
                ),
            )
            assert payment.status_code == 201, payment.text
            for role, credentials in headers.items():
                receipt = await client.get(
                    f'/api/v1/school/fees/receipts/{payment.json()["id"]}',
                    headers=credentials,
                )
                assert receipt.status_code == (
                    200 if role in {"GLOBAL_ADMIN", "FEE_COLLECTOR", "VIEWER", "CLASS_TEACHER", "ACADEMIC_CONTROLLER", "OFFICE_CLERK"} else 403
                )
            subject = await client.post(
                "/api/v1/school/setup/subjects",
                headers=headers["ACADEMIC_CONTROLLER"],
                json=dict(name="Science", code="SCI"),
            )
            assert subject.status_code == 201, subject.text
            configured = await client.put(
                "/api/v1/school/setup/classes/" + str(ids["class"]) + "/subjects",
                headers=headers["ACADEMIC_CONTROLLER"],
                json={
                    "academic_session_id": str(ids["session"]),
                    "subject_ids": [str(ids["subject"])],
                },
            )
            assert configured.status_code == 200, configured.text
            overview = (
                await client.get("/api/v1/school/setup/classes/overview", headers=admin)
            ).json()
            assert overview[0]["subject_count"] == 1
            timetable = await client.post(
                "/api/v1/school/timetable/generate-school",
                headers=headers["ACADEMIC_CONTROLLER"],
                json=dict(
                    academic_session_id=str(ids["session"]),
                    weekdays=[0],
                    periods_per_day=1,
                    start_time="09:00",
                    period_duration=40,
                    requirements=[
                        dict(
                            class_id=str(ids["class"]),
                            section_id=str(ids["section"]),
                            subject_id=str(ids["subject"]),
                            teacher_id=str(ids["teacher"]),
                            periods_per_week=1,
                        )
                    ],
                ),
            )
            assert timetable.status_code == 201, timetable.text
            assert (
                await client.put(
                    "/api/v1/school/setup/classes/" + str(ids["class"]) + "/subjects",
                    headers=admin,
                    json={
                        "academic_session_id": str(ids["session"]),
                        "subject_ids": [],
                    },
                )
            ).status_code == 409
            assert (
                await client.get(
                    f'/api/v1/school/teachers/{ids["teacher"]}',
                    headers=headers["OFFICE_CLERK"],
                )
            ).json()["schedule"] == []
            assert (
                len(
                    (
                        await client.get(
                            f'/api/v1/school/teachers/{ids["teacher"]}',
                            headers=headers["ACADEMIC_CONTROLLER"],
                        )
                    ).json()["schedule"]
                )
                == 1
            )
            for role in ["OFFICE_CLERK", "FEE_COLLECTOR"]:
                detail = (
                    await client.get(
                        f'/api/v1/school/setup/classes/{ids["class"]}/details',
                        headers=headers[role],
                        params={"section_id": str(ids["section"])},
                    )
                ).json()
                assert detail["timetable_assignments"] == []
                if role == "FEE_COLLECTOR":
                    assert detail["teachers"] == []
            pending = await client.post(
                "/api/v1/school/admissions",
                headers=headers["OFFICE_CLERK"],
                json=dict(
                    student_name="Three Step Student",
                    guardian_name="Guardian",
                    guardian_phone="9999999999",
                    target_class_id=str(ids["class"]),
                ),
            )
            assert (
                pending.status_code == 201 and pending.json()["status"] == "PENDING"
            ), pending.text
            admission_id = pending.json()["id"]
            assert (
                await client.patch(
                    "/api/v1/school/admissions/" + admission_id,
                    headers=headers["OFFICE_CLERK"],
                    json={"status": "APPLIED"},
                )
            ).status_code == 422
            approved = await client.patch(
                "/api/v1/school/admissions/" + admission_id,
                headers=headers["OFFICE_CLERK"],
                json={"status": "APPROVED"},
            )
            assert (
                approved.status_code == 200 and approved.json()["status"] == "APPROVED"
            )
            placement = dict(
                academic_session_id=str(ids["session"]),
                class_id=str(ids["class"]),
                section_id=None,
                roll_no=1,
            )
            finalized = await asyncio.gather(
                *[
                    client.post(
                        "/api/v1/school/admissions/" + admission_id + "/enroll",
                        headers=headers["OFFICE_CLERK"],
                        json=placement,
                    )
                    for _ in range(2)
                ]
            )
            assert sorted(r.status_code for r in finalized) == [200, 409], [
                r.text for r in finalized
            ]
            final = next(r.json() for r in finalized if r.status_code == 200)
            assert final["status"] == "FINAL_ENROLLED" and final["student_id"]
            assert (
                await client.patch(
                    "/api/v1/school/admissions/" + admission_id,
                    headers=headers["OFFICE_CLERK"],
                    json={"status": "REJECTED"},
                )
            ).status_code == 409
            assert (
                await client.patch(
                    "/api/v1/school/theme",
                    headers=admin,
                    json={"theme_preset": "emerald"},
                )
            ).status_code == 200
            issue_payload = dict(
                request_id=str(uuid.uuid4()),
                recipient_type="STUDENT",
                student_id=str(ids["student"]),
                academic_session_id=str(ids["session"]),
                certificate_type="BONAFIDE",
                purpose="Scholarship",
            )
            issued = await client.post(
                "/api/v1/school/certificates", headers=admin, json=issue_payload
            )
            assert issued.status_code == 201, issued.text
            certificate = issued.json()
            assert certificate["snapshot_data"]["recipient_name"] == "Updated Student"
            assert "aadhaar" not in str(certificate["snapshot_data"]).lower()
            repeated = await client.post(
                "/api/v1/school/certificates", headers=admin, json=issue_payload
            )
            assert (
                repeated.status_code == 201
                and repeated.json()["id"] == certificate["id"]
            )
            assert (
                await client.post(
                    "/api/v1/school/certificates",
                    headers=admin,
                    json={**issue_payload, "purpose": "Different"},
                )
            ).status_code == 409
            staff_cert = await client.post(
                "/api/v1/school/certificates",
                headers=admin,
                json=dict(
                    request_id=str(uuid.uuid4()),
                    recipient_type="TEACHER",
                    teacher_id=str(ids["teacher"]),
                    certificate_type="BONAFIDE",
                ),
            )
            assert staff_cert.status_code == 201, staff_cert.text
            async with SessionLocal() as db:
                db.add(
                    StudentResult(
                        school_id=ids["school"],
                        enrollment_id=ids["enrollment"],
                        subject_id=ids["subject"],
                        assessment_name="Document permission exam",
                        marks_obtained=80,
                        maximum_marks=100,
                    )
                )
                await db.commit()
            for role, credentials in headers.items():
                for kind, permitted in [
                    ("ID_CARD", {"GLOBAL_ADMIN", "OFFICE_CLERK", "ACADEMIC_CONTROLLER"}),
                    ("BONAFIDE", {"GLOBAL_ADMIN", "OFFICE_CLERK", "ACADEMIC_CONTROLLER"}),
                    ("REPORT_CARD", {"GLOBAL_ADMIN", "ACADEMIC_CONTROLLER", "OFFICE_CLERK", "CLASS_TEACHER"}),
                    ("TC", {"GLOBAL_ADMIN", "ACADEMIC_CONTROLLER", "OFFICE_CLERK"}),
                ]:
                    candidate = {
                        **issue_payload,
                        "request_id": str(uuid.uuid4()),
                        "certificate_type": kind,
                        "assessment_name": "Document permission exam"
                        if kind == "REPORT_CARD"
                        else None,
                        "issue_date": (today - timedelta(days=3)).isoformat()
                        if kind == "BONAFIDE"
                        else None,
                    }
                    response = await client.post(
                        "/api/v1/school/certificates",
                        headers=credentials,
                        json=candidate,
                    )
                    assert response.status_code == (
                        201 if role in permitted else 403
                    ), (role, kind, response.status_code, response.text)
                    if kind != "TC":
                        legacy = {
                            key: candidate[key]
                            for key in [
                                "request_id",
                                "assessment_name",
                                "purpose",
                                "issue_date",
                            ]
                        }
                        legacy.update(enrollment_id=str(ids["enrollment"]), kind=kind)
                        old_endpoint = await client.post(
                            "/api/v1/school/students/"
                            + str(ids["student"])
                            + "/documents",
                            headers=credentials,
                            json=legacy,
                        )
                        assert old_endpoint.status_code == (
                            201 if role in permitted else 403
                        ), (role, kind, old_endpoint.text)
                        if role in permitted:
                            assert old_endpoint.json()["id"] == response.json()["id"]
                    if role in permitted:
                        public = (
                            await client.get(
                                "/api/v1/school/certificates",
                                headers=credentials,
                                params={"student_id": str(ids["student"])},
                            )
                        ).json()
                        row = next(
                            row for row in public if row["id"] == response.json()["id"]
                        )
                        assert row["issued_by"] == (
                            "Test Admin"
                            if role == "GLOBAL_ADMIN"
                            else accounts[role]["full_name"]
                        )
                        if kind == "BONAFIDE":
                            assert (
                                row["issue_date"] == candidate["issue_date"]
                                and row["details"] == "Scholarship"
                            )
                if role not in {"GLOBAL_ADMIN", "ACADEMIC_CONTROLLER", "OFFICE_CLERK"}:
                    assert (
                        await client.post(
                            "/api/v1/school/certificates",
                            headers=credentials,
                            json={
                                "request_id": str(uuid.uuid4()),
                                "recipient_type": "TEACHER",
                                "teacher_id": str(ids["teacher"]),
                                "certificate_type": "ID_CARD",
                            },
                        )
                    ).status_code == 403
            # CR80 cards: same batch request is atomic/idempotent and school scoped.
            bulk_payload = dict(
                request_id=str(uuid.uuid4()),
                academic_session_id=str(ids["session"]),
                class_id=str(ids["class"]),
                section_id=str(ids["section"]),
                orientation="PORTRAIT",
                include_qr=True,
            )
            for role, credentials in headers.items():
                if role in {"GLOBAL_ADMIN", "OFFICE_CLERK", "ACADEMIC_CONTROLLER"}:
                    continue
                denied = await client.post(
                    "/api/v1/school/certificates/bulk-id-cards",
                    headers=credentials,
                    json=bulk_payload,
                )
                assert denied.status_code == 403, (role, denied.text)
            bulk_responses = await asyncio.gather(
                *[
                    client.post(
                        "/api/v1/school/certificates/bulk-id-cards",
                        headers=admin,
                        json=bulk_payload,
                    )
                    for _ in range(2)
                ]
            )
            assert all(r.status_code == 201 for r in bulk_responses), [
                r.text for r in bulk_responses
            ]
            cards = bulk_responses[0].json()
            assert cards and [r["id"] for r in cards] == [
                r["id"] for r in bulk_responses[1].json()
            ]
            assert len({r["student_id"] for r in cards}) == len(cards)
            assert all(
                r["snapshot_data"]["orientation"] == "PORTRAIT"
                and r["snapshot_data"]["qr_data"].startswith("data:image/png;base64,")
                for r in cards
            )
            assert (
                await client.post(
                    "/api/v1/school/certificates/bulk-id-cards",
                    headers=admin,
                    json={**bulk_payload, "orientation": "LANDSCAPE"},
                )
            ).status_code == 409
            assert (
                await client.post(
                    "/api/v1/school/certificates/bulk-id-cards",
                    headers=token(ids["other_admin"], "GLOBAL_ADMIN", ids["foreign"]),
                    json={**bulk_payload, "request_id": str(uuid.uuid4())},
                )
            ).status_code == 404
            clerk_batch = await client.post(
                "/api/v1/school/certificates/bulk-id-cards",
                headers=headers["OFFICE_CLERK"],
                json={
                    **bulk_payload,
                    "request_id": str(uuid.uuid4()),
                    "orientation": "LANDSCAPE",
                    "include_qr": False,
                },
            )
            assert clerk_batch.status_code == 201, clerk_batch.text
            assert all("qr_data" not in c["snapshot_data"] for c in clerk_batch.json())
            for letter in ["EXPERIENCE_LETTER", "RELIEVING_LETTER"]:
                issued_letter = await client.post(
                    "/api/v1/school/certificates",
                    headers=admin,
                    json=dict(
                        request_id=str(uuid.uuid4()),
                        recipient_type="TEACHER",
                        teacher_id=str(ids["teacher"]),
                        certificate_type=letter,
                        last_working_date=today.isoformat(),
                        purpose="Employment record",
                    ),
                )
                assert issued_letter.status_code == 201, issued_letter.text
                assert (
                    issued_letter.json()["snapshot_data"]["last_working_date"]
                    == today.isoformat()
                )
            for role, credentials in headers.items():
                teacher_clearance = await client.post(
                    "/api/v1/school/certificates",
                    headers=credentials,
                    json=dict(
                        request_id=str(uuid.uuid4()),
                        recipient_type="TEACHER",
                        teacher_id=str(ids["teacher"]),
                        certificate_type="NO_DUES",
                        clearance_confirmed=True,
                    ),
                )
                assert teacher_clearance.status_code == (
                    201 if role in {"GLOBAL_ADMIN", "ACADEMIC_CONTROLLER", "OFFICE_CLERK"} else 403
                ), (role, teacher_clearance.text)
                student_clearance = await client.post(
                    "/api/v1/school/certificates",
                    headers=credentials,
                    json=dict(
                        request_id=str(uuid.uuid4()),
                        recipient_type="STUDENT",
                        student_id=str(ids["student"]),
                        academic_session_id=str(ids["session"]),
                        certificate_type="NO_DUES",
                    ),
                )
                assert student_clearance.status_code == (
                    409 if role in {"GLOBAL_ADMIN", "ACADEMIC_CONTROLLER", "OFFICE_CLERK", "FEE_COLLECTOR"} else 403
                ), (role, student_clearance.text)
            report_search = await client.get(
                "/api/v1/school/certificates",
                headers=admin,
                params={"q": "Document permission exam"},
            )
            assert report_search.status_code == 200 and report_search.json()
            assert all(
                r["certificate_type"] == "REPORT_CARD" for r in report_search.json()
            )
            report = (
                await client.get(
                    "/api/v1/school/certificates/" + report_search.json()[0]["id"],
                    headers=admin,
                )
            ).json()
            assert report["snapshot_data"]["results"][0]["grade"] == "A"
            assert "remarks" not in report["snapshot_data"]["results"][0]
            updated_profile = await client.patch(
                "/api/v1/school/settings",
                headers=admin,
                json={
                    "name": "Updated document school",
                    "school_code": code,
                    "address": "Test school address",
                    "affiliation_no": "AFF-123",
                    "email": "office@example.com",
                    "phone": "+91 9999999999",
                },
            )
            assert updated_profile.status_code == 200, updated_profile.text
            assert (
                updated_profile.json()["theme_config"]["email"] == "office@example.com"
            )
            assert (
                await client.patch(
                    "/api/v1/school/settings",
                    headers=admin,
                    json={"name": "Conflict school", "school_code": code + "-OTHER"},
                )
            ).status_code == 409
            saved_history = (
                await client.get(
                    "/api/v1/school/students/" + str(ids["student"]) + "/documents",
                    headers=admin,
                )
            ).json()
            assert any(row["id"] == certificate["id"] for row in saved_history)
            import base64
            from io import BytesIO
            from PIL import Image

            cover_buffer = BytesIO()
            Image.new("RGB", (16, 16), "white").save(cover_buffer, format="PNG")
            cover = (
                "data:image/png;base64,"
                + base64.b64encode(cover_buffer.getvalue()).decode()
            )
            cover_update = await client.patch(
                "/api/v1/school/settings",
                headers=admin,
                json={"name": "School cover test", "login_cover_data": cover},
            )
            assert cover_update.status_code == 200, cover_update.text
            public = await client.get(
                "/api/v1/auth/school-branding", params={"school_code": code.lower()}
            )
            assert public.status_code == 200 and public.json()["cover_data"] == cover
            assert set(public.json()) == {
                "school_code",
                "primary",
                "accent",
                "cover_data",
            }
            assert public.headers["cache-control"] == "no-store"
            assert (
                await client.patch(
                    "/api/v1/school/settings",
                    headers=admin,
                    json={
                        "name": "School cover test",
                        "login_cover_data": "data:image/svg+xml;base64,PHN2Zy8+",
                    },
                )
            ).status_code == 422
            assert (
                await client.get(
                    "/api/v1/auth/school-branding",
                    params={"school_code": "UNKNOWN-CODE"},
                )
            ).json()["cover_data"] == ""
            # First-period protection also applies to direct cell deletion.
            first_slot = (
                await client.get(
                    "/api/v1/school/timetable",
                    headers=admin,
                    params={"academic_session_id": str(ids["session"])},
                )
            ).json()[0]
            assert first_slot["period_number"] == 1 and first_slot["teacher_id"] == str(
                ids["teacher"]
            )
            assert (
                await client.delete(
                    "/api/v1/school/timetable/" + first_slot["id"], headers=admin
                )
            ).status_code == 409
            rollover = await client.post(
                "/api/v1/school/enrollments/promote",
                headers=headers["ACADEMIC_CONTROLLER"],
                json=dict(
                    from_session_id=str(ids["session"]),
                    from_class_id=str(ids["class"]),
                    from_section_id=str(ids["section"]),
                    to_session_id=str(ids["next_session"]),
                    entries=[
                        dict(enrollment_id=str(ids["enrollment"]), action="DETAIN")
                    ],
                ),
            )
            assert rollover.status_code == 200, rollover.text
            result = dict(
                enrollment_id=str(ids["enrollment"]),
                subject_id=str(ids["subject"]),
                assessment_name="Test",
                marks_obtained="80",
                maximum_marks="100",
            )
            assert (
                await client.post(
                    f'/api/v1/school/students/{ids["student"]}/results',
                    headers=headers["ACADEMIC_CONTROLLER"],
                    json=result,
                )
            ).status_code == 201
            result["assessment_name"] = "Test enabled module"
            async with SessionLocal() as db:
                db.add(SchoolModule(school_id=ids["school"], module_code="EXAMS"))
                await db.commit()
            assert (
                await client.post(
                    f'/api/v1/school/students/{ids["student"]}/results',
                    headers=headers["ACADEMIC_CONTROLLER"],
                    json=result,
                )
            ).status_code == 201
            for role, credentials in headers.items():
                dashboard = (
                    await client.get("/api/v1/school/dashboard", headers=credentials)
                ).json()
                assert dashboard["role"] == role
                if role == "OFFICE_CLERK":
                    assert dashboard["fees_enabled"]
                if role == "FEE_COLLECTOR":
                    assert dashboard["today_collected"] == "50.00"
            other = token(ids["other_admin"], "GLOBAL_ADMIN", ids["foreign"])
            assert (
                await client.get(
                    "/api/v1/school/certificates/" + certificate["id"], headers=other
                )
            ).status_code == 404
            assert (
                await client.get("/api/v1/school/certificates", headers=other)
            ).json() == []
            assert (
                await client.get(
                    f'/api/v1/school/students/{ids["student"]}', headers=other
                )
            ).status_code == 404
            # New administrator tools: strict role/tenant boundaries and transaction-local summaries.
            for role, credentials in headers.items():
                assert (
                    await client.get(
                        "/api/v1/data-explorer/schema", headers=credentials
                    )
                ).status_code == (200 if role == "GLOBAL_ADMIN" else 403)
                assert (
                    await client.get("/api/v1/audit-logs", headers=credentials)
                ).status_code == (200 if role == "GLOBAL_ADMIN" else 403)
            schema = (
                await client.get("/api/v1/data-explorer/schema", headers=admin)
            ).json()
            assert len(schema) == 12
            assert all(
                not {
                    "id",
                    "school_id",
                    "password_hash",
                    "receipt_no",
                    "created_at",
                    "updated_at",
                }
                & set(spec["editable_columns"])
                for spec in schema
            )
            data = (
                await client.get(
                    "/api/v1/data-explorer/students",
                    headers=admin,
                    params={"q": "Updated Student"},
                )
            ).json()
            assert (
                data["total"] == 1
                and "school_id" not in data["rows"][0]
                and "profile_data" not in data["rows"][0]
            )
            assert (
                await client.patch(
                    f'/api/v1/data-explorer/students/{ids["student"]}',
                    headers=admin,
                    json={"school_id": str(ids["foreign"])},
                )
            ).status_code == 422
            assert (
                await client.patch(
                    f'/api/v1/data-explorer/students/{ids["student"]}',
                    headers=other,
                    json={"full_name": "Intruder"},
                )
            ).status_code == 404
            changed = await client.patch(
                f'/api/v1/data-explorer/students/{ids["student"]}',
                headers=admin,
                json={"full_name": "Explorer Student"},
            )
            assert changed.status_code == 200, changed.text
            frozen = (
                await client.get(
                    "/api/v1/school/certificates/" + certificate["id"], headers=admin
                )
            ).json()
            assert frozen["snapshot_data"] == certificate["snapshot_data"]
            component_id = (
                await client.get("/api/v1/school/fees/components", headers=admin)
            ).json()[0]["id"]
            assert (
                await client.patch(
                    f"/api/v1/data-explorer/fee_components/{component_id}",
                    headers=admin,
                    json={"amount": "99"},
                )
            ).status_code == 409
            before_failed = (
                await client.get(
                    "/api/v1/audit-logs", headers=admin, params={"module": "Subjects"}
                )
            ).json()["total"]
            duplicate = await client.patch(
                "/api/v1/data-explorer/subjects/" + subject.json()["id"],
                headers=admin,
                json={"code": "MATH"},
            )
            assert duplicate.status_code == 409, duplicate.text
            assert (
                await client.get(
                    "/api/v1/audit-logs", headers=admin, params={"module": "Subjects"}
                )
            ).json()["total"] == before_failed
            logs = (
                await client.get(
                    "/api/v1/audit-logs",
                    headers=admin,
                    params={"q": "Explorer Student"},
                )
            ).json()
            assert logs["total"] >= 1 and all(
                "summary" in row and "before_data" not in row and "school_id" not in row
                for row in logs["rows"]
            )
            assert (
                await client.get(
                    "/api/v1/audit-logs",
                    headers=other,
                    params={"q": "Explorer Student"},
                )
            ).json()["total"] == 0
            audit_snapshots = []
            for row in logs["rows"]:
                response = await client.get(
                    "/api/v1/audit-logs/" + row["id"], headers=admin
                )
                assert response.status_code == 200, response.text
                audit_snapshots.append(response.json()["changes"])
                assert (
                    await client.get("/api/v1/audit-logs/" + row["id"], headers=other)
                ).status_code == 404
                assert (
                    await client.get(
                        "/api/v1/audit-logs/" + row["id"], headers=headers["VIEWER"]
                    )
                ).status_code == 403
            assert any(
                change.get("old", {}).get("Full name") == "Updated Student"
                and change.get("new", {}).get("Full name") == "Explorer Student"
                for change in audit_snapshots
            ), audit_snapshots
            assert "123456789012" not in str(audit_snapshots)
            details = (
                await client.get(
                    "/api/v1/school/setup/subjects/" + str(ids["subject"]) + "/details",
                    headers=admin,
                )
            ).json()
            assert (
                details["teacher_count"] == 1
                and details["teachers"][0]["id"] == "RBAC-T-0001"
            )
            assert details["teachers"][0]["classes"] == ["5 A"]

            async with SessionLocal() as db:
                teacher_record = await db.get(Teacher, ids["teacher"])
                teacher_record.email = accounts["CLASS_TEACHER"]["email"]
                await db.commit()
                root = await db.scalar(
                    select(User)
                    .join(user_roles, user_roles.c.user_id == User.id)
                    .where(user_roles.c.role_code == "ROOT", User.school_id.is_(None))
                )
            assert root, "Seed Root before running the verifier"
            root_headers = {
                "Authorization": "Bearer "
                + create_access_token(user_id=str(root.id), role="ROOT", school_id=None)
            }
            assert (
                await client.get("/api/v1/data-explorer/schema", headers=root_headers)
            ).status_code == 403
            assert (
                await client.get("/api/v1/school/certificates", headers=root_headers)
            ).status_code == 403
            root_logs = await client.get(
                "/api/v1/audit-logs", headers=root_headers, params={"school_code": code}
            )
            assert (
                root_logs.status_code == 200
                and root_logs.json()["total"] > 0
                and all(row["school"] == code for row in root_logs.json()["rows"])
            )
            teacher_roster = await client.get(
                "/api/v1/school/attendance/teachers",
                headers=headers["CLASS_TEACHER"],
                params={"month": today.replace(day=1).isoformat()},
            )
            assert (
                teacher_roster.status_code == 200
                and len(teacher_roster.json()["teachers"]) == 1
            )
            self_payload = dict(
                attendance_date=today.isoformat(),
                entries=[dict(teacher_id=str(ids["teacher"]), status="PRESENT")],
            )
            self_mark = await client.post(
                "/api/v1/school/attendance/teachers",
                headers=headers["CLASS_TEACHER"],
                json=self_payload,
            )
            assert self_mark.status_code == (
                409 if today.weekday() == 6 else 200
            ), self_mark.text
            assert (
                await client.post(
                    "/api/v1/school/attendance/teachers",
                    headers=headers["CLASS_TEACHER"],
                    json={
                        **self_payload,
                        "entries": [
                            dict(teacher_id=str(uuid.uuid4()), status="PRESENT")
                        ],
                    },
                )
            ).status_code == 403
            assert (
                await client.post(
                    "/api/v1/school/attendance/teachers",
                    headers=headers["CLASS_TEACHER"],
                    json={
                        **self_payload,
                        "attendance_date": (today - timedelta(days=1)).isoformat(),
                    },
                )
            ).status_code == (409 if (today-timedelta(days=1)).weekday()==6 else 200)
            assert (
                await client.get(
                    f'/api/v1/school/students/{ids["student"]}/attendance',
                    headers=headers["CLASS_TEACHER"],
                    params={"month": today.replace(day=1).isoformat()},
                )
            ).status_code == 200
            assert (
                await client.get(
                    f'/api/v1/school/students/{ids["student"]}/attendance',
                    headers=headers["FEE_COLLECTOR"],
                    params={"month": today.replace(day=1).isoformat()},
                )
            ).status_code == 403
            assert (
                await client.delete(
                    "/api/v1/audit-logs",
                    headers=headers["VIEWER"],
                    params={"confirmation": "DELETE LOGS"},
                )
            ).status_code == 403
            assert (
                await client.delete(
                    "/api/v1/audit-logs",
                    headers=admin,
                    params={"confirmation": "wrong"},
                )
            ).status_code == 422
            removed = await client.delete(
                "/api/v1/audit-logs",
                headers=admin,
                params={"confirmation": "DELETE LOGS", "q": "Explorer Student"},
            )
            assert (
                removed.status_code == 200 and removed.json()["deleted"] >= 1
            ), removed.text
            assert (
                await client.get(
                    "/api/v1/audit-logs", headers=admin, params={"module": "Audit Logs"}
                )
            ).json()["total"] >= 1
            from scripts.verify_operational_updates import verify_operational_updates
            await verify_operational_updates(client, headers, ids, today)
            from scripts.verify_secure_documents_and_results import verify_secure_documents_and_results
            await verify_secure_documents_and_results(client, headers, ids, root_headers)
            root_removed = await client.delete(
                "/api/v1/audit-logs",
                headers=root_headers,
                params={"confirmation": "DELETE LOGS", "school_code": code},
            )
            assert (
                root_removed.status_code == 200 and root_removed.json()["deleted"] > 0
            )
        print(
            "PASS: all six roles, shared login, allowed reads/writes, forbidden APIs, role-slot races, immutable roles, deactivation, admin escalation, feature gating, scoped dashboards and tenant isolation."
        )
    finally:
        async with SessionLocal() as db:
            await db.execute(
                delete(AuditLog).where(
                    AuditLog.school_code.in_([code, code + "-OTHER"])
                )
            )
            await db.execute(
                delete(School).where(School.id.in_([ids["school"], ids["foreign"]]))
            )
            await db.commit()
        from app.modules.uploads.storage import remove_school_files
        for school_id in [ids['school'],ids['foreign']]:
            await remove_school_files(school_id)
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
