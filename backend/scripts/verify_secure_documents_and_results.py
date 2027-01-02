"""New result-entry/upload/origin/session checks in the isolated RBAC tenant."""

import uuid
from app.core.security import create_access_token, decode_access_token
from app.core.session_tokens import session_key
from app.core.redis import redis_client


async def verify_secure_documents_and_results(client, headers, ids, root_headers):
    credentials = {
        **headers,
        "ROOT": root_headers,
        "FOREIGN": {
            "Authorization": "Bearer "
            + create_access_token(
                user_id=str(ids["other_admin"]),
                role="GLOBAL_ADMIN",
                school_id=str(ids["foreign"]),
            )
        },
    }

    async def call(method, path, role="GLOBAL_ADMIN", status=200, raw=False, **kwargs):
        response = await client.request(
            method, "/api/v1" + path, headers=credentials[role], **kwargs
        )
        assert response.status_code == status, (
            role,
            method,
            path,
            response.status_code,
            response.text[:200],
        )
        return response if raw else response.json() if response.content else None

    students = await call("GET", "/school/students")
    student = next(row for row in students if row["full_name"] == "Acceptance Student")
    student_id = student["id"]
    enrollment_id = student["enrollment_id"]
    class_id = student["class_id"]
    teachers = await call("GET", "/school/teachers")
    teacher = next(row for row in teachers if row["full_name"] == "Acceptance Teacher")
    # Mother Aadhaar is optional, including when an otherwise complete profile is edited.
    profile = await call("GET", f"/school/students/{student_id}", "OFFICE_CLERK")
    data = {
        key: profile[key]
        for key in [
            "full_name",
            "gender",
            "dob",
            "guardian_name",
            "guardian_phone",
            "profile",
        ]
    }
    data["profile"]["mother_aadhaar"] = None
    changed = await call(
        "PATCH", f"/school/students/{student_id}/profile", "OFFICE_CLERK", json=data
    )
    assert changed["profile_complete"] and changed["profile"]["mother_aadhaar"] is None
    # Class/session subjects, not the global school catalog, control batch results.
    extra = await call(
        "POST",
        "/school/setup/subjects",
        "ACADEMIC_CONTROLLER",
        201,
        json={"name": "Batch Science", "code": "BSCI"},
    )
    unassigned = await call(
        "POST",
        "/school/setup/subjects",
        "ACADEMIC_CONTROLLER",
        201,
        json={"name": "Unassigned Music", "code": "UMUS"},
    )
    scope = {
        "academic_session_id": str(ids["session"]),
        "subject_ids": [str(ids["subject"]), extra["id"]],
    }
    await call(
        "PUT",
        f"/school/setup/classes/{class_id}/subjects",
        "ACADEMIC_CONTROLLER",
        json=scope,
    )
    entry = await call(
        "GET",
        f"/school/students/{student_id}/results/entry?enrollment_id={enrollment_id}",
        "CLASS_TEACHER",
    )
    assert {row["id"] for row in entry["subjects"]} == set(scope["subject_ids"])
    rows = [
        {
            "subject_id": subject,
            "maximum_marks": "100",
            "marks_obtained": "85",
            "remarks": "Good progress",
        }
        for subject in scope["subject_ids"]
    ]
    payload = {
        "enrollment_id": enrollment_id,
        "assessment_name": "Batch assessment",
        "results": rows,
    }
    for role in ["OFFICE_CLERK", "FEE_COLLECTOR", "VIEWER", "ROOT"]:
        await call(
            "POST",
            f"/school/students/{student_id}/results/batch",
            role,
            403,
            json=payload,
        )
    await call(
        "POST",
        f"/school/students/{student_id}/results/batch",
        "CLASS_TEACHER",
        json=payload,
    )
    await call(
        "POST",
        f"/school/students/{student_id}/results/batch",
        "ACADEMIC_CONTROLLER",
        422,
        json={**payload, "results": [rows[0], {**rows[1], "marks_obtained": "101"}]},
    )
    await call(
        "POST",
        f"/school/students/{student_id}/results/batch",
        "CLASS_TEACHER",
        422,
        json={**payload, "results": [rows[0]]},
    )
    await call(
        "POST",
        f"/school/students/{student_id}/results/batch",
        "CLASS_TEACHER",
        422,
        json={
            **payload,
            "results": [rows[0], {**rows[1], "subject_id": unassigned["id"]}],
        },
    )
    await call(
        "POST",
        f"/school/students/{student_id}/results",
        "CLASS_TEACHER",
        422,
        json={
            "enrollment_id": enrollment_id,
            "assessment_name": "Invalid subject",
            "subject_id": unassigned["id"],
            "maximum_marks": "100",
            "marks_obtained": "80",
        },
    )
    saved = await call("GET", f"/school/students/{student_id}", "ACADEMIC_CONTROLLER")
    results = next(row for row in saved["enrollments"] if row["id"] == enrollment_id)[
        "results"
    ]
    assert (
        len([row for row in results if row["assessment_name"] == "Batch assessment"])
        == 2
    )
    assert all(
        row["marks_obtained"] == "85.00"
        for row in results
        if row["assessment_name"] == "Batch assessment"
    )
    for role in [
        "OFFICE_CLERK",
        "FEE_COLLECTOR",
        "VIEWER",
        "CLASS_TEACHER",
        "ACADEMIC_CONTROLLER",
    ]:
        await call("GET", f"/school/fees/students/{student_id}", role)
        await call(
            "POST", "/school/fees/payments", role, 403, json={}
        ) if role != "FEE_COLLECTOR" else None
    # Office may qualify a new teacher for a subject, but cannot assign a class/section.
    added = await call(
        "POST",
        "/school/teachers",
        "OFFICE_CLERK",
        201,
        json={
            "full_name": "Office qualified teacher",
            "subject_ids": [str(ids["subject"])],
        },
    )
    assert (
        added["subject_ids"] == [str(ids["subject"])]
        and added["eligible_class_sections"] == []
    )
    await call(
        "POST",
        "/school/teachers",
        "OFFICE_CLERK",
        403,
        json={
            "full_name": "Forbidden class assignment",
            "subject_ids": [str(ids["subject"])],
            "assigned_class_id": class_id,
            "assigned_section_id": student["section_id"],
        },
    )
    # Every supported certificate type is tested against every role, with valid prerequisites.
    for role in credentials:
        if role == "FOREIGN":
            continue
        for kind in [
            "ID_CARD",
            "BONAFIDE",
            "TC",
            "REPORT_CARD",
            "NO_DUES",
            "EXPERIENCE_LETTER",
            "RELIEVING_LETTER",
            "EMPLOYMENT_CERTIFICATE",
        ]:
            recipient = (
                "TEACHER"
                if kind
                in ["EXPERIENCE_LETTER", "RELIEVING_LETTER", "EMPLOYMENT_CERTIFICATE"]
                else "STUDENT"
            )
            permitted = (
                role in {"GLOBAL_ADMIN", "OFFICE_CLERK", "ACADEMIC_CONTROLLER"}
                or role == "CLASS_TEACHER"
                and kind == "REPORT_CARD"
                or role == "FEE_COLLECTOR"
                and kind == "NO_DUES"
            )
            body = {
                "request_id": str(uuid.uuid4()),
                "recipient_type": recipient,
                "teacher_id": teacher["id"] if recipient == "TEACHER" else None,
                "student_id": student_id if recipient == "STUDENT" else None,
                "academic_session_id": str(ids["session"]),
                "certificate_type": kind,
                "assessment_name": "Batch assessment"
                if kind == "REPORT_CARD"
                else None,
                "last_working_date": "2099-06-30"
                if kind == "RELIEVING_LETTER"
                else None,
            }
            # Previously cleared student gets no new fees from an extra subject assignment.
            await call(
                "POST",
                "/school/certificates",
                role,
                201 if permitted else 403,
                json=body,
            )
        await call(
            "POST",
            "/school/certificates",
            role,
            422
            if role
            in {
                "GLOBAL_ADMIN",
                "OFFICE_CLERK",
                "ACADEMIC_CONTROLLER",
                "CLASS_TEACHER",
                "FEE_COLLECTOR",
            }
            else 403,
            json={
                "request_id": str(uuid.uuid4()),
                "recipient_type": "STUDENT",
                "student_id": student_id,
                "certificate_type": "FEE_RECEIPT",
            },
        )
    # Private uploads: no public paths, no foreign IDs and no weaker role read/write route.
    pdf = b"%PDF-1.4\n1 0 obj << /Type /Catalog >> endobj\n%%EOF"
    uploaded = []
    for role in ["GLOBAL_ADMIN", "OFFICE_CLERK", "ACADEMIC_CONTROLLER"]:
        for kind, id in [("STUDENT", student_id), ("TEACHER", teacher["id"])]:
            record = await call(
                "POST",
                "/school/uploaded-documents",
                role,
                201,
                data={
                    "recipient_type": kind,
                    "recipient_id": id,
                    "title": "Private uploaded proof",
                    "document_type": "OTHER",
                },
                files={"file": ("../../proof.pdf", pdf, "application/pdf")},
            )
            assert (
                "storage_key" not in record
                and record["original_filename"] == "proof.pdf"
            )
            uploaded.append(record)
    for role in ["CLASS_TEACHER", "FEE_COLLECTOR", "VIEWER", "ROOT"]:
        await call(
            "GET",
            f"/school/uploaded-documents?recipient_type=STUDENT&recipient_id={student_id}",
            role,
            403,
        )
        await call(
            "POST",
            "/school/uploaded-documents",
            role,
            403,
            data={
                "recipient_type": "STUDENT",
                "recipient_id": student_id,
                "title": "Forbidden",
                "document_type": "OTHER",
            },
            files={"file": ("proof.pdf", pdf, "application/pdf")},
        )
        await call(
            "GET", f"/school/uploaded-documents/{uploaded[0]['id']}/file", role, 403
        )
        await call(
            "DELETE", f"/school/uploaded-documents/{uploaded[0]['id']}", role, 403
        )
    for role in ["GLOBAL_ADMIN", "OFFICE_CLERK", "ACADEMIC_CONTROLLER"]:
        response = await call(
            "GET",
            f"/school/uploaded-documents/{uploaded[0]['id']}/file",
            role,
            raw=True,
        )
        assert (
            response.content == pdf
            and response.headers["content-type"] == "application/pdf"
        )
        assert (
            "attachment" in response.headers["content-disposition"]
            and response.headers["cache-control"] == "no-store"
        )
    await call(
        "GET", f"/school/uploaded-documents/{uploaded[0]['id']}/file", "FOREIGN", 404
    )
    await call(
        "POST",
        "/school/uploaded-documents",
        "FOREIGN",
        404,
        data={
            "recipient_type": "STUDENT",
            "recipient_id": student_id,
            "title": "Foreign",
            "document_type": "OTHER",
        },
        files={"file": ("proof.pdf", pdf, "application/pdf")},
    )
    data = {
        "recipient_type": "STUDENT",
        "recipient_id": student_id,
        "title": "Invalid upload",
        "document_type": "OTHER",
    }
    for filename, body in [
        ("active.svg", b"<svg/>"),
        ("fake.pdf", b"<html>active content</html>"),
        ("fake.png", b"not-an-image"),
    ]:
        await call(
            "POST",
            "/school/uploaded-documents",
            "OFFICE_CLERK",
            422,
            data=data,
            files={"file": (filename, body, "application/octet-stream")},
        )
    await call(
        "POST",
        "/school/uploaded-documents",
        "OFFICE_CLERK",
        413,
        data=data,
        files={"file": ("large.pdf", b"x" * (10 * 1024 * 1024 + 1), "application/pdf")},
    )
    for record in uploaded:
        await call(
            "DELETE", f"/school/uploaded-documents/{record['id']}", "OFFICE_CLERK", 204
        )
    # Cross-origin mutation rejects before application access; trusted CLI requests still work.
    response = await client.post(
        "/api/v1/school/fees/payments",
        headers={**headers["GLOBAL_ADMIN"], "Origin": "https://untrusted.invalid"},
        json={},
    )
    assert response.status_code == 403
    # Logout invalidates the exact old cookie/bearer session, without blocking a new sign-in.
    claims = decode_access_token(headers["VIEWER"]["Authorization"].split()[1])
    token = create_access_token(
        user_id=claims["sub"], role="VIEWER", school_id=str(ids["school"]),session_version=claims.get("sv",0)
    )
    token_headers = {"Authorization": "Bearer " + token}
    try:
        assert (
            await client.get("/api/v1/auth/me", headers=token_headers)
        ).status_code == 200
        assert (
            await client.post("/api/v1/auth/logout", headers=token_headers)
        ).status_code == 204
        assert (
            await client.get("/api/v1/auth/me", headers=token_headers)
        ).status_code == 401
        fresh = create_access_token(
            user_id=claims["sub"], role="VIEWER", school_id=str(ids["school"]),session_version=claims.get("sv",0)
        )
        assert (
            fresh != token
            and (
                await client.get(
                    "/api/v1/auth/me", headers={"Authorization": "Bearer " + fresh}
                )
            ).status_code
            == 200
        )
    finally:
        await redis_client.delete(session_key(token))
    print(
        "PASS: class-scoped atomic assessments, optional mother Aadhaar, Office fee/subject access, complete document-role matrix, secure uploads/downloads, tenant isolation, origin checks and logout replay rejection."
    )
