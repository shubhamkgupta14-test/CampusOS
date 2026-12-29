import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.main import app
from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.data_explorer.registry import EDITABLE_SCHEMA_REGISTRY
from app.modules.data_explorer.router import edit
from app.modules.attendance.teachers import save_teacher_attendance, TeacherSave


@pytest.mark.parametrize('role',['ROOT','CLASS_TEACHER','OFFICE_CLERK','FEE_COLLECTOR','ACADEMIC_CONTROLLER','VIEWER'])
def test_explorer_is_forbidden_for_every_non_global_admin(role):
    original=dict(app.dependency_overrides)
    async def db():
        yield SimpleNamespace()
    app.dependency_overrides[get_db]=db
    app.dependency_overrides[get_current_user]=lambda:SimpleNamespace(role=role,school_id=uuid.uuid4())
    try:
        with TestClient(app) as client:
            for method,path in [('GET','/data-explorer/schema'),('GET','/data-explorer/search'),('GET','/data-explorer/students'),('PATCH',f'/data-explorer/students/{uuid.uuid4()}')]:
                assert client.request(method,'/api/v1'+path,json={} if method=='PATCH' else None).status_code==403
            if role!='ROOT':
                assert client.get('/api/v1/audit-logs').status_code==403
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original)


@pytest.mark.asyncio
async def test_explorer_rejects_immutable_and_unknown_fields_before_mutation():
    db=SimpleNamespace(scalar=AsyncMock(),commit=AsyncMock())
    for field in ['id','school_id','created_at','updated_at','password_hash','admission_no','unknown']:
        with pytest.raises(HTTPException) as error:
            await edit('students',uuid.uuid4(),{field:'changed'},db,SimpleNamespace(school_id=uuid.uuid4()))
        assert error.value.status_code==422
    db.scalar.assert_not_awaited()
    db.commit.assert_not_awaited()


def test_registry_never_exposes_passwords_aadhaar_or_system_fields_as_editable():
    assert len(EDITABLE_SCHEMA_REGISTRY)==12
    for spec in EDITABLE_SCHEMA_REGISTRY.values():
        assert not {'password_hash','profile_data','school_id'} & set(spec['visible_columns'])
        assert not {'id','school_id','created_at','updated_at','receipt_no'} & set(spec['editable_columns'])


@pytest.mark.asyncio
async def test_teacher_cannot_submit_another_teacher_id():
    from datetime import date
    own=SimpleNamespace(id=uuid.uuid4())
    db=SimpleNamespace(scalar=AsyncMock(),scalars=AsyncMock(return_value=SimpleNamespace(all=lambda:[own])),execute=AsyncMock(),commit=AsyncMock())
    payload=TeacherSave(attendance_date=date.today(),entries=[{'teacher_id':uuid.uuid4(),'status':'PRESENT'}])
    with pytest.raises(HTTPException) as error:
        await save_teacher_attendance(payload,db,SimpleNamespace(role='CLASS_TEACHER',school_id=uuid.uuid4(),email='teacher@example.com'))
    assert error.value.status_code==403
    db.execute.assert_not_awaited()
