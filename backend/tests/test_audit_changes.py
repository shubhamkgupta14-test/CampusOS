import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from fastapi import HTTPException
from sqlalchemy.orm.attributes import set_committed_value
from app.modules.admissions.models import Student
from app.modules.audit.service import safe_changes
from app.modules.audit.router import audit_details


def test_only_changed_safe_fields_enter_audit_snapshots():
    student = Student(full_name='Old name', guardian_phone='9000000000', profile_data={'aadhaar':'123456789012'})
    set_committed_value(student, 'full_name', 'Old name')
    student.full_name = 'New name'
    result = safe_changes(student, 'UPDATE')
    assert result['old'] == {'Full name': 'Old name'}
    assert result['new'] == {'Full name': 'New name'}
    assert 'aadhaar' not in str(result).lower()
    assert 'school_id' not in str(result)


@pytest.mark.asyncio
async def test_audit_detail_is_tenant_scoped_and_restricted():
    sid = uuid.uuid4()
    row = SimpleNamespace(summary='Updated student name', changes={'old':{'Full name':'Old'},'new':{'Full name':'New'}}, created_at=datetime.now(timezone.utc))
    db = SimpleNamespace(scalar=AsyncMock(return_value=row))
    for role in ['CLASS_TEACHER','OFFICE_CLERK','FEE_COLLECTOR','ACADEMIC_CONTROLLER','VIEWER']:
        with pytest.raises(HTTPException) as error:
            await audit_details(uuid.uuid4(), db, SimpleNamespace(role=role,school_id=sid))
        assert error.value.status_code == 403
    db.scalar.assert_not_awaited()
    result = await audit_details(uuid.uuid4(), db, SimpleNamespace(role='GLOBAL_ADMIN',school_id=sid))
    query = db.scalar.call_args.args[0].compile()
    assert sid in query.params.values()
    assert result['changes']['new'] == {'Full name':'New'}
    db.scalar.return_value = None
    with pytest.raises(HTTPException) as error:
        await audit_details(uuid.uuid4(), db, SimpleNamespace(role='GLOBAL_ADMIN',school_id=sid))
    assert error.value.status_code == 404
