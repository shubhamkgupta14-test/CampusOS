from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
import asyncio
import pytest
from fastapi import HTTPException
from app.modules.admissions.applications import transition, Transition, enroll

def test_enquiry_cannot_skip_application():
    item = SimpleNamespace(status='ENQUIRY')
    with patch('app.modules.admissions.applications.get_application', AsyncMock(return_value=item)):
        with pytest.raises(HTTPException) as error:
            asyncio.run(transition('id', Transition(status='APPROVED'), AsyncMock(), SimpleNamespace()))
        assert error.value.status_code == 409

def test_application_cannot_skip_stages():
    item = SimpleNamespace(status='ENQUIRY')
    with patch('app.modules.admissions.applications.get_application', AsyncMock(return_value=item)):
        with pytest.raises(HTTPException):
            asyncio.run(transition('id', Transition(status='APPROVED', documents_checked=True), AsyncMock(), SimpleNamespace()))

def test_enrollment_rejects_already_enrolled_application():
    item = SimpleNamespace(status='ENROLLED', student_id='existing')
    with patch('app.modules.admissions.applications.get_application', AsyncMock(return_value=item)):
        with pytest.raises(HTTPException) as error:
            asyncio.run(enroll('id', None, AsyncMock(), SimpleNamespace()))
        assert error.value.status_code == 409

@pytest.mark.parametrize('current,target', [('ENQUIRY', 'APPLIED'), ('APPLIED', 'APPROVED'), ('ENQUIRY', 'REJECTED'), ('APPROVED', 'REJECTED')])
def test_allowed_admission_transitions(current, target):
    item = SimpleNamespace(status=current)
    db = AsyncMock()
    with patch('app.modules.admissions.applications.get_application', AsyncMock(return_value=item)):
        result = asyncio.run(transition('id', Transition(status=target), db, SimpleNamespace()))
    assert result.status == target
    db.commit.assert_awaited_once()

def test_rejected_admission_is_locked():
    item = SimpleNamespace(status='REJECTED')
    with patch('app.modules.admissions.applications.get_application', AsyncMock(return_value=item)):
        with pytest.raises(HTTPException):
            asyncio.run(transition('id', Transition(status='APPLIED'), AsyncMock(), SimpleNamespace()))
