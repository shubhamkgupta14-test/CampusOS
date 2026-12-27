from datetime import date, timedelta
from types import SimpleNamespace
import pytest
from app.modules.admissions.models import StudentStatus
from app.modules.admissions.router import display_status
from app.modules.enrollments.router import require_current_session
from fastapi import HTTPException

@pytest.mark.parametrize('action,expected', [('PROMOTE', 'PROMOTED'), ('DETAIN', 'DETAINED'), ('PASS_OUT', 'PASSED_OUT'), ('SKIP', 'SKIP')])
def test_rollover_outcome_precedes_stored_active_status(action, expected):
    enrollment = SimpleNamespace(status=StudentStatus.ACTIVE)
    session = SimpleNamespace(is_active=True, start_date=date.today(), end_date=date.today() + timedelta(days=1))
    assert display_status(enrollment, session, action) == expected

def test_only_current_session_displays_active():
    enrollment = SimpleNamespace(status=StudentStatus.ACTIVE)
    past = SimpleNamespace(is_active=False, start_date=date.today() - timedelta(days=60), end_date=date.today() - timedelta(days=30))
    assert display_status(enrollment, past, None) == 'SKIP'
    past.is_active = True
    assert display_status(enrollment, past, None) == 'SKIP'
    current = SimpleNamespace(is_active=True, start_date=date.today(), end_date=date.today() + timedelta(days=30))
    assert display_status(enrollment, current, None) == 'ACTIVE'

@pytest.mark.parametrize('active,offset', [(False, 30), (True, -1)])
def test_source_and_tools_reject_inactive_or_expired_sessions(active, offset):
    with pytest.raises(HTTPException):
        require_current_session(SimpleNamespace(is_active=active, end_date=date.today() + timedelta(days=offset)))
