"""Additional API acceptance checks called by the isolated six-role verifier."""

import base64
import uuid
from io import BytesIO
from datetime import timedelta
from PIL import Image


def checked(response, status=200):
    assert response.status_code == status, (
        response.request.method,
        response.request.url.path,
        response.status_code,
        response.text[:350],
    )
    return response.json() if response.content else None


async def verify_operational_updates(client, headers, ids, today):
    async def request(method, path, role="GLOBAL_ADMIN", status=200, **kwargs):
        return checked(
            await client.request(
                method, "/api/v1" + path, headers=headers[role], **kwargs
            ),
            status,
        )

    # Uploaded logo and public school metadata must be consistent for all six roles.
    image = BytesIO()
    Image.new("RGB", (2, 2), "blue").save(image, format="PNG")
    logo = "data:image/png;base64," + base64.b64encode(image.getvalue()).decode()
    school = await request("GET", "/school/settings")
    await request(
        "PATCH",
        "/school/settings",
        json={
            "name": school["name"],
            "board_type": "CBSE",
            "affiliation_no": "TEST-123",
            "logo_data": logo,
        },
    )
    for role in headers:
        branding = await request("GET", "/school/branding", role)
        assert branding["theme_config"]["logo_data"] == logo
        assert branding["theme_config"]["board_type"] == "CBSE"
        assert not any(
            "Session ends" in item["title"]
            for item in (await request("GET", "/school/dashboard", role))["events"]
        )
    c = await request(
        "POST",
        "/school/setup/classes",
        "ACADEMIC_CONTROLLER",
        201,
        json={"name": "Acceptance 8"},
    )
    section = await request(
        "POST",
        "/school/setup/sections",
        "ACADEMIC_CONTROLLER",
        201,
        json={"class_id": c["id"], "name": "A"},
    )
    scope = {"academic_session_id": str(ids["session"]), "class_id": c["id"]}
    # Batch structures either save all components or save nothing.
    components = await request(
        "POST",
        "/school/fees/components/batch",
        "ACADEMIC_CONTROLLER",
        201,
        json={
            **scope,
            "components": [
                {"name": "Tuition", "kind": "MONTHLY", "amount": "100"},
                {"name": "Books", "kind": "OTHER", "amount": "20"},
                {"name": "Sports", "kind": "OTHER", "amount": "30"},
            ],
        },
    )
    await request(
        "POST",
        "/school/fees/components/batch",
        "ACADEMIC_CONTROLLER",
        409,
        json={
            **scope,
            "components": [
                {"name": "Must roll back", "kind": "OTHER", "amount": "10"},
                {"name": "Books", "kind": "OTHER", "amount": "10"},
            ],
        },
    )
    all_components = await request("GET", "/school/fees/components", "OFFICE_CLERK")
    assert not any(row["name"] == "Must roll back" for row in all_components)
    for role in ["FEE_COLLECTOR", "CLASS_TEACHER", "OFFICE_CLERK", "VIEWER"]:
        await request(
            "POST",
            "/school/fees/components/batch",
            role,
            403,
            json={
                **scope,
                "components": [{"name": "Forbidden", "kind": "OTHER", "amount": "10"}],
            },
        )
    # Every extended admission field survives approval and atomic final enrollment.
    profile = dict(
        aadhaar="555566667777",
        father_name="Acceptance Father",
        father_aadhaar="111122223333",
        mother_name="Acceptance Mother",
        mother_aadhaar="222233334444",
        address="Acceptance address",
        blood_group="AB+",
        emergency_contact_name="Acceptance Guardian",
        emergency_contact_phone="9998887776",
        previous_schools=[
            dict(
                school_name="Previous Academy",
                address="Previous address",
                class_name="7",
                start_year=2024,
                end_year=2026,
                marks="85%",
            )
        ],
    )
    admission = await request(
        "POST",
        "/school/admissions",
        "OFFICE_CLERK",
        201,
        json={
            "student_name": "Acceptance Student",
            "target_class_id": c["id"],
            "guardian_name": "Acceptance Guardian",
            "guardian_phone": "9998887776",
            "dob": "2014-04-10",
            "gender": "FEMALE",
            "profile": profile,
        },
    )
    await request(
        "PATCH",
        f"/school/admissions/{admission['id']}",
        "OFFICE_CLERK",
        json={"status": "APPROVED"},
    )
    admission = await request(
        "POST",
        f"/school/admissions/{admission['id']}/enroll",
        "OFFICE_CLERK",
        200,
        json={**scope, "section_id": section["id"], "roll_no": 1},
    )
    student_id = admission["student_id"]
    detail = await request("GET", f"/school/students/{student_id}", "OFFICE_CLERK")
    assert all(detail["profile"][key] == value for key, value in profile.items())
    assert detail["dob"] == "2014-04-10" and detail["gender"] == "FEMALE"
    assert (await request("GET", f"/school/students/{student_id}", "CLASS_TEACHER"))[
        "profile"
    ]["father_aadhaar"] == "********3333"
    enrollment = detail["enrollments"][0]
    # Office enters teacher information; Academic can assign exact sections without editing identity.
    teacher_profile = dict(
        aadhaar="333344445555",
        dob="1990-02-10",
        gender="MALE",
        joining_date=today.isoformat(),
        designation="Subject teacher",
        employment_type="FULL_TIME",
        qualifications="B.Ed.",
        specialization="Math",
        address="Teacher address",
        blood_group="O-",
        emergency_contact_name="Teacher emergency",
        emergency_contact_phone="9998887775",
        experience=[
            dict(
                school_name="Previous School",
                designation="Teacher",
                start_year=2020,
                end_year=2025,
                subjects="Math",
                remarks="Previous experience",
            )
        ],
    )
    teacher = await request(
        "POST",
        "/school/teachers",
        "OFFICE_CLERK",
        201,
        json={
            "full_name": "Acceptance Teacher",
            "email": "acceptance@example.com",
            "phone": "9998887775",
            "profile": teacher_profile,
        },
    )
    teacher_id = teacher["id"]
    saved_teacher = await request(
        "GET", f"/school/teachers/{teacher_id}", "OFFICE_CLERK"
    )
    assert saved_teacher["profile"] == teacher_profile
    assignments = {
        "subject_ids": [str(ids["subject"])],
        "eligible_class_sections": [{"class_id": c["id"], "section_id": section["id"]}],
        "assigned_class_id": None,
        "assigned_section_id": None,
    }
    await request(
        "PUT",
        f"/school/teachers/{teacher_id}/assignments",
        "ACADEMIC_CONTROLLER",
        json=assignments,
    )
    await request(
        "PUT",
        f"/school/teachers/{teacher_id}/assignments",
        "OFFICE_CLERK",
        403,
        json=assignments,
    )
    await request(
        "PUT",
        f"/school/teachers/{teacher_id}/assignments",
        "ACADEMIC_CONTROLLER",
        422,
        json={**assignments, "full_name": "Not permitted"},
    )
    await request(
        "PUT",
        f"/school/setup/classes/{c['id']}/quick-assignment",
        "ACADEMIC_CONTROLLER",
        json={
            "kind": "teacher",
            "section_id": section["id"],
            "recipient_id": teacher_id,
        },
    )
    await request(
        "PUT",
        f"/school/setup/classes/{c['id']}/quick-assignment",
        "ACADEMIC_CONTROLLER",
        json={
            "kind": "monitor",
            "section_id": section["id"],
            "recipient_id": enrollment["id"],
        },
    )
    class_detail = await request(
        "GET", f"/school/setup/classes/{c['id']}/details?section_id={section['id']}"
    )
    assert (
        class_detail["class_teacher"] == "Acceptance Teacher"
        and class_detail["monitor"] == "Acceptance Student"
    )
    second = await request(
        "POST",
        "/school/setup/sections",
        "ACADEMIC_CONTROLLER",
        201,
        json={"class_id": c["id"], "name": "B"},
    )
    await request(
        "PUT",
        f"/school/setup/classes/{c['id']}/subjects",
        "ACADEMIC_CONTROLLER",
        json={**scope, "subject_ids": [str(ids["subject"])]},
    )
    await request(
        "POST",
        "/school/timetable/generate",
        "ACADEMIC_CONTROLLER",
        400,
        json={
            "academic_session_id": str(ids["session"]),
            "weekdays": [0],
            "periods_per_day": 1,
            "start_time": "08:00",
            "period_duration": 40,
            "requirements": [
                {
                    "class_id": c["id"],
                    "section_id": second["id"],
                    "subject_id": str(ids["subject"]),
                    "teacher_id": teacher_id,
                    "periods_per_week": 1,
                }
            ],
        },
    )
    # A correction needs a reason; initial marking does not. Teachers can mark another teacher.
    day = today if today.weekday() != 6 else today - timedelta(days=1)
    attendance = {
        **scope,
        "section_id": section["id"],
        "attendance_date": day.isoformat(),
        "entries": [{"student_id": student_id, "status": "PRESENT"}],
    }
    await request("POST", "/school/attendance", "CLASS_TEACHER", json=attendance)
    corrected = {
        **attendance,
        "entries": [{"student_id": student_id, "status": "ABSENT"}],
    }
    await request("POST", "/school/attendance", "CLASS_TEACHER", 422, json=corrected)
    await request(
        "POST",
        "/school/attendance",
        "CLASS_TEACHER",
        json={**corrected, "reason": "Corrected after guardian confirmation"},
    )
    teacher_attendance = {
        "attendance_date": day.isoformat(),
        "entries": [{"teacher_id": teacher_id, "status": "PRESENT"}],
    }
    await request(
        "POST", "/school/attendance/teachers", "CLASS_TEACHER", json=teacher_attendance
    )
    corrected_teacher = {
        **teacher_attendance,
        "entries": [{"teacher_id": teacher_id, "status": "LATE"}],
    }
    await request(
        "POST",
        "/school/attendance/teachers",
        "CLASS_TEACHER",
        422,
        json=corrected_teacher,
    )
    await request(
        "POST",
        "/school/attendance/teachers",
        "CLASS_TEACHER",
        json={**corrected_teacher, "reason": "Arrival register correction"},
    )
    # Fee collector can issue clearance only after all configured fees are settled.
    certificate = {
        "request_id": str(uuid.uuid4()),
        "recipient_type": "STUDENT",
        "student_id": student_id,
        "academic_session_id": str(ids["session"]),
        "certificate_type": "NO_DUES",
    }
    await request(
        "POST", "/school/certificates", "FEE_COLLECTOR", 409, json=certificate
    )
    ledger = await request(
        "GET", f"/school/fees/students/{student_id}", "FEE_COLLECTOR"
    )
    current = next(
        row for row in ledger["history"] if row["enrollment_id"] == enrollment["id"]
    )
    payment = await request(
        "POST",
        "/school/fees/payments",
        "FEE_COLLECTOR",
        201,
        json={
            "request_id": str(uuid.uuid4()),
            "enrollment_id": enrollment["id"],
            "tuition_amount": str(
                sum(float(month["due"]) for month in current["months"])
            ),
            "other": [
                {"component_id": component["id"], "amount": component["amount"]}
                for component in components
                if component["kind"] == "OTHER"
            ],
            "mode": "CASH",
        },
    )
    clearance = await request(
        "POST", "/school/certificates", "FEE_COLLECTOR", 201, json=certificate
    )
    assert clearance["certificate_type"] == "NO_DUES"
    receipt_rows = await request(
        "GET",
        f"/school/certificates?student_id={student_id}&certificate_type=FEE_RECEIPT",
        "FEE_COLLECTOR",
    )
    assert (
        len(receipt_rows) == 1
        and payment["receipt_no"] == receipt_rows[0]["certificate_no"]
    )
    # Teacher bulk cards use the same frozen history and support section-specific multiselects.
    bulk = {
        "request_id": str(uuid.uuid4()),
        "recipient_type": "TEACHER",
        **scope,
        "class_ids": [c["id"]],
        "section_ids": [section["id"]],
        "include_qr": True,
    }
    cards = await request(
        "POST",
        "/school/certificates/bulk-id-cards",
        "ACADEMIC_CONTROLLER",
        201,
        json=bulk,
    )
    assert (
        len(cards) == 1
        and cards[0]["teacher_id"] == teacher_id
        and cards[0]["snapshot_data"]["school_logo"] == logo
    )
    retry = await request(
        "POST",
        "/school/certificates/bulk-id-cards",
        "ACADEMIC_CONTROLLER",
        201,
        json=bulk,
    )
    assert retry[0]["id"] == cards[0]["id"]
    await request("GET", f"/school/certificates/{cards[0]['id']}", "FEE_COLLECTOR", 403)
    logs = await request(
        "GET", "/audit-logs", params={"q": "Arrival register correction"}
    )
    assert logs["total"] >= 1
    print(
        "PASS: expanded role workflows, branding, complete profiles, atomic batch fees, section eligibility, quick assignments, correction reasons, clearance and teacher bulk IDs."
    )
