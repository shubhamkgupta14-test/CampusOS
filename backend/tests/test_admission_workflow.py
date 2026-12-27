from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
import asyncio
import pytest
from fastapi import HTTPException
from app.modules.admissions.applications import transition, Transition, enroll

def test_approval_requires_document_confirmation():
    item = SimpleNamespace(status='DOCUMENT_CHECK')
    with patch('app.modules.admissions.applications.get_application', AsyncMock(return_value=item)):
        with pytest.raises(HTTPException) as error:
            asyncio.run(transition('id', Transition(status='APPROVED'), AsyncMock(), SimpleNamespace()))
        assert error.value.status_code == 400

def test_application_cannot_skip_stages():
    item = SimpleNamespace(status='INQUIRY')
    with patch('app.modules.admissions.applications.get_application', AsyncMock(return_value=item)):
        with pytest.raises(HTTPException):
            asyncio.run(transition('id', Transition(status='APPROVED', documents_checked=True), AsyncMock(), SimpleNamespace()))

def test_enrollment_rejects_already_enrolled_application():
    item = SimpleNamespace(status='ENROLLED', student_id='existing')
    with patch('app.modules.admissions.applications.get_application', AsyncMock(return_value=item)):
        with pytest.raises(HTTPException) as error:
            asyncio.run(enroll('id', None, AsyncMock(), SimpleNamespace()))
        assert error.value.status_code == 409
