import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock
from typing import get_args

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.db import get_db
from app.core.deps import get_current_user, require_school_access, SchoolAdmin
from app.core.permissions import allowed, request_resource
from app.modules.users.accounts import check_slot

READ = {
    "GLOBAL_ADMIN": {
        "dashboard",
        "sessions",
        "classes",
        "subjects",
        "students",
        "student_profile",
        "teachers",
        "admissions",
        "attendance",
        "timetable",
        "promotion",
        "fees",
        "fee_structures",
        "documents",
        "settings",
        "users",
    },
    "CLASS_TEACHER": {
        "student_profile",
        "dashboard",
        "sessions",
        "classes",
        "subjects",
        "students",
        "attendance",
        "timetable",
    },
    "OFFICE_CLERK": {
        "dashboard",
        "sessions",
        "classes",
        "subjects",
        "students",
        "student_profile",
        "teachers",
        "admissions",
        "documents",
    },
    "FEE_COLLECTOR": {
        "students",
        "student_profile",
        "dashboard",
        "sessions",
        "classes",
        "fees",
        "fee_structures",
    },
    "ACADEMIC_CONTROLLER": {
        "dashboard",
        "sessions",
        "classes",
        "subjects",
        "students",
        "student_profile",
        "teachers",
        "attendance",
        "timetable",
        "promotion",
        "documents",
    },
    "VIEWER": {
        "dashboard",
        "sessions",
        "classes",
        "subjects",
        "students",
        "student_profile",
        "teachers",
        "admissions",
        "attendance",
        "timetable",
        "fees",
        "fee_structures",
        "documents",
    },
}
WRITE = {
    "GLOBAL_ADMIN": {
        "sessions",
        "classes",
        "subjects",
        "students",
        "student_profile",
        "teacher_profile",
        "teachers",
        "admissions",
        "attendance",
        "timetable",
        "promotion",
        "fee_structures",
        "fee_collection",
        "document_issuance",
        "settings",
        "users",
        "student_academics",
    },
    "CLASS_TEACHER": {"attendance"},
    "OFFICE_CLERK": {
        "admissions",
        "student_profile",
        "teacher_profile",
        "document_issuance",
    },
    "FEE_COLLECTOR": {"fee_collection"},
    "ACADEMIC_CONTROLLER": {
        "sessions",
        "classes",
        "subjects",
        "timetable",
        "promotion",
        "student_academics",
        "document_issuance",
    },
    "VIEWER": set(),
}
# Expanded operational role boundaries (January 2027).
READ['CLASS_TEACHER'].update({'teachers','fees','fee_structures','documents'})
READ['OFFICE_CLERK'].update({'fee_structures','fees'})
READ['FEE_COLLECTOR'].add('documents')
READ['ACADEMIC_CONTROLLER'].update({'fees','fee_structures'})
WRITE['CLASS_TEACHER'].update({'student_academics','document_issuance'})
WRITE['FEE_COLLECTOR'].add('document_issuance')
WRITE['ACADEMIC_CONTROLLER'].add('fee_structures')
IDENTIFIER = str(uuid.uuid4())
READ_PATHS = {
    "dashboard": "/school/dashboard",
    "sessions": "/school/setup/sessions",
    "classes": "/school/setup/classes",
    "subjects": "/school/setup/subjects",
    "students": "/school/students",
    "student_profile": f"/school/students/{IDENTIFIER}",
    "teachers": "/school/teachers",
    "admissions": "/school/admissions",
    "attendance": "/school/attendance",
    "timetable": "/school/timetable",
    "promotion": "/school/enrollments/roster",
    "fees": "/school/fees/register",
    "fee_structures": "/school/fees/components",
    "documents": f"/school/students/{IDENTIFIER}/documents",
    "settings": "/school/settings",
    "users": "/users",
}
WRITE_PATHS = {
    "sessions": ("POST", "/school/setup/sessions"),
    "classes": ("POST", "/school/setup/classes"),
    "subjects": ("POST", "/school/setup/subjects"),
    "students": ("POST", "/school/students"),
    "student_profile": ("PATCH", f"/school/students/{IDENTIFIER}/profile"),
    "teacher_profile": ("POST", "/school/teachers"),
    "teachers": ("DELETE", f"/school/teachers/{IDENTIFIER}"),
    "admissions": ("POST", "/school/admissions"),
    "attendance": ("POST", "/school/attendance"),
    "timetable": ("POST", "/school/timetable/generate-school"),
    "promotion": ("POST", "/school/enrollments/promote"),
    "fee_structures": ("POST", "/school/fees/components"),
    "fee_collection": ("POST", "/school/fees/payments"),
    "document_issuance": ("POST", f"/school/students/{IDENTIFIER}/documents"),
    "settings": ("PATCH", "/school/settings"),
    "users": ("POST", "/users"),
    "student_academics": ("POST", f"/school/students/{IDENTIFIER}/results"),
}


@pytest.mark.parametrize("role", READ)
def test_fixed_role_read_write_matrix(role):
    for resource in READ_PATHS:
        assert allowed(role, resource) == (resource in READ[role]), (role, resource)
    for resource in WRITE_PATHS:
        assert allowed(role, resource, True) == (resource in WRITE[role]), (
            role,
            resource,
        )
    assert not allowed("CUSTOM_ADMIN", "users", True)
    assert not allowed(role, "unknown_module")


@pytest.mark.parametrize("role", READ)
def test_all_forbidden_modules_and_writes_return_403_from_route_dependencies(role):
    original = dict(app.dependency_overrides)

    async def database():
        yield SimpleNamespace()

    app.dependency_overrides[get_db] = database
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=uuid.uuid4(), school_id=uuid.uuid4(), role=role
    )
    try:
        with TestClient(app) as client:
            for resource, path in READ_PATHS.items():
                assert request_resource("/api/v1" + path, "GET") == resource
                if resource not in READ[role]:
                    assert client.get("/api/v1" + path).status_code == 403, (role, path)
            for resource, (method, path) in WRITE_PATHS.items():
                assert request_resource("/api/v1" + path, method) == resource
                if resource not in WRITE[role]:
                    assert (
                        client.request(method, "/api/v1" + path, json={}).status_code
                        == 403
                    ), (role, method, path)
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original)


def test_every_school_and_user_route_has_a_permission_or_admin_dependency():
    admin_check = get_args(SchoolAdmin)[1].dependency

    def checks(dependant):
        return [
            dependant.call,
            *[call for child in dependant.dependencies for call in checks(child)],
        ]

    routes = [route for item in app.routes for route in (item.effective_route_contexts() if hasattr(item,"effective_route_contexts") else [item])]
    for route in routes:
        if route.path.startswith(("/api/v1/school/", "/api/v1/users")):
            dependencies = checks(route.dependant)
            assert (
                require_school_access in dependencies or admin_check in dependencies
            ), route.path


@pytest.mark.asyncio
async def test_role_slots_include_inactive_accounts_and_reject_admin_or_custom_roles():
    from fastapi import HTTPException

    db = SimpleNamespace(scalar=AsyncMock(return_value=uuid.uuid4()))
    with pytest.raises(HTTPException) as error:
        await check_slot(db, uuid.uuid4(), "VIEWER")
    assert (
        error.value.status_code == 409
        and error.value.detail["code"] == "ROLE_LIMIT_REACHED"
    )
    for role in ["GLOBAL_ADMIN", "ROOT", "CUSTOM_ADMIN"]:
        with pytest.raises(HTTPException) as error:
            await check_slot(db, uuid.uuid4(), role)
        assert error.value.status_code == 403


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "requested_role", ["OFFICE_CLERK", "FEE_COLLECTOR", "ACADEMIC_CONTROLLER", "VIEWER"]
)
async def test_existing_user_role_is_immutable_before_any_updates(requested_role):
    from fastapi import HTTPException
    from app.modules.users.accounts import AccountUpdate, update_account

    school_id, user_id = uuid.uuid4(), uuid.uuid4()
    user = SimpleNamespace(
        id=user_id,
        full_name="Original Name",
        email="original@example.com",
        is_active=True,
        password_hash="original-hash",
        roles=[SimpleNamespace(code="CLASS_TEACHER")],
    )
    db = SimpleNamespace(
        scalar=AsyncMock(side_effect=[SimpleNamespace(bundle_code="BASIC"), user]),
        commit=AsyncMock(),
    )
    payload = AccountUpdate(
        full_name="Changed Name",
        email="changed@example.com",
        role=requested_role,
        is_active=False,
        password="Changed-Password",
    )
    with pytest.raises(HTTPException) as error:
        await update_account(user_id, payload, db, SimpleNamespace(school_id=school_id))
    assert (
        error.value.status_code == 409
        and error.value.detail["code"] == "ROLE_IMMUTABLE"
    )
    assert (
        user.full_name == "Original Name"
        and user.email == "original@example.com"
        and user.is_active
    )
    assert (
        user.password_hash == "original-hash" and user.roles[0].code == "CLASS_TEACHER"
    )
    db.commit.assert_not_awaited()
