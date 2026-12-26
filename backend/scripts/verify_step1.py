"""Exercise the complete Build Step 1 exit gate against the configured database."""

import asyncio
from datetime import date

import httpx

from app.main import app


async def request(client: httpx.AsyncClient, method: str, path: str, expected: int, **kwargs):
    response = await client.request(method, path, **kwargs)
    assert response.status_code == expected, f"{method} {path}: {response.status_code} {response.text}"
    return response


async def verify() -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://verification") as client:
        root_login = await request(
            client, "POST", "/api/v1/auth/root/login", 200,
            json={"email": "root@campusos.dev", "password": "ChangeMe123!"},
        )
        root_headers = {"Authorization": f"Bearer {root_login.json()['access_token']}"}
        existing = await request(client, "GET", "/api/v1/root/schools/SCH-001", 404, headers=root_headers)
        assert existing.status_code == 404
        created = await request(
            client, "POST", "/api/v1/root/schools", 201, headers=root_headers,
            json={
                "school_code": "SCH-001", "name": "Verification School", "bundle_code": "BASIC",
                "theme_preset": "ocean_blue", "add_on_modules": [], "admin_name": "Global Admin",
                "admin_email": "admin@example.com",
            },
        )
        assert created.json()["temporary_password"] == "CampusOS123!"
        school_login = await request(
            client, "POST", "/api/v1/auth/login", 200,
            json={"school_code": "SCH-001", "email": "admin@example.com", "password": "CampusOS123!"},
        )
        admin_headers = {"Authorization": f"Bearer {school_login.json()['access_token']}"}
        theme = await request(client, "PATCH", "/api/v1/school/theme", 200, headers=admin_headers, json={"theme_preset": "emerald"})
        assert theme.json()["theme_config"]["preset"] == "emerald"
        session = (await request(client, "POST", "/api/v1/school/setup/sessions", 201, headers=admin_headers, json={"name": "2026-27", "start_date": str(date(2026, 4, 1)), "end_date": str(date(2027, 3, 31))})).json()
        await request(client, "POST", f"/api/v1/school/setup/sessions/{session['id']}/activate", 200, headers=admin_headers)
        school_class = (await request(client, "POST", "/api/v1/school/setup/classes", 201, headers=admin_headers, json={"name": "Grade 10", "display_order": 10})).json()
        section = (await request(client, "POST", "/api/v1/school/setup/sections", 201, headers=admin_headers, json={"class_id": school_class["id"], "name": "A"})).json()
        subject = (await request(client, "POST", "/api/v1/school/setup/subjects", 201, headers=admin_headers, json={"name": "Mathematics", "code": "MATH"})).json()
        await request(client, "POST", "/api/v1/school/teachers", 201, headers=admin_headers, json={"employee_code": "T-001", "full_name": "Test Teacher", "email": "teacher@example.com", "phone": "9999999999", "subject_ids": [subject["id"]], "assigned_class_id": school_class["id"], "assigned_section_id": section["id"]})
        await request(client, "POST", "/api/v1/school/students", 201, headers=admin_headers, json={"admission_no": "A-001", "full_name": "Test Student", "gender": "OTHER", "dob": "2011-05-10", "guardian_name": "Test Guardian", "guardian_phone": "9999999998", "academic_session_id": session["id"], "class_id": school_class["id"], "section_id": section["id"], "roll_no": 1, "status": "ACTIVE"})
        await request(client, "PATCH", "/api/v1/root/schools/SCH-001/status", 200, headers=root_headers, json={"status": "DISABLED"})
        await request(client, "POST", "/api/v1/auth/login", 403, json={"school_code": "SCH-001", "email": "admin@example.com", "password": "CampusOS123!"})
        await request(client, "PATCH", "/api/v1/root/schools/SCH-001/status", 200, headers=root_headers, json={"status": "ACTIVE"})
        await request(client, "POST", "/api/v1/auth/login", 200, json={"school_code": "SCH-001", "email": "admin@example.com", "password": "CampusOS123!"})
        await request(client, "DELETE", "/api/v1/root/schools/SCH-001", 204, headers=root_headers, json={"confirmation_code": "SCH-001"})
        await request(client, "GET", "/api/v1/root/schools/SCH-001", 404, headers=root_headers)
        await request(client, "GET", "/api/v1/auth/me", 200, headers=root_headers)
    print("Build Step 1 exit gate passed")


if __name__ == "__main__":
    asyncio.run(verify())
