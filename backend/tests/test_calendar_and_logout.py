import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
from app.main import app
from app.core.permissions import allowed
from app.modules.events.router import EventInput
from app.modules.users.profile_schemas import TeacherProfileFields


def test_logout_returns_empty_204_and_expires_session_cookie():
    with TestClient(app) as client:
        response = client.post('/api/v1/auth/logout')
    assert response.status_code == 204 and response.content == b''
    assert 'Max-Age=0' in response.headers['set-cookie']


def test_calendar_roles_and_date_validation():
    for role in ['GLOBAL_ADMIN', 'ACADEMIC_CONTROLLER']:
        assert allowed(role, 'events', True)
    for role in ['CLASS_TEACHER', 'OFFICE_CLERK', 'FEE_COLLECTOR', 'VIEWER']:
        assert allowed(role, 'events') and not allowed(role, 'events', True)
    with pytest.raises(ValidationError):
        EventInput(title='Holiday', start_date='2026-12-30', end_date='2026-12-29')


def test_teacher_aadhaar_optional_but_validated():
    assert TeacherProfileFields().aadhaar == ''
    assert TeacherProfileFields(aadhaar='123456789012').aadhaar == '123456789012'
    with pytest.raises(ValidationError):
        TeacherProfileFields(aadhaar='1234')
