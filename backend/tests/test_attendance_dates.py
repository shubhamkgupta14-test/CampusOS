import uuid
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.attendance.router import router


def attendance_client():
    db = SimpleNamespace(scalars=AsyncMock(return_value=SimpleNamespace(all=lambda: [])))
    app = FastAPI()
    app.include_router(router)
    async def database():
        yield db
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(school_id=uuid.uuid4(), role='GLOBAL_ADMIN')
    return TestClient(app), db


def test_attendance_query_binds_native_date_for_today_and_yesterday():
    client, db = attendance_client()
    params = dict(academic_session_id=str(uuid.uuid4()), class_id=str(uuid.uuid4()))
    for value in ['2026-12-28', '2026-12-27']:
        response = client.get('/school/attendance', params={**params, 'attendance_date': value})
        assert response.status_code == 200
        query = db.scalars.call_args.args[0]
        bound_dates = [item for item in query.compile().params.values() if isinstance(item, date)]
        assert bound_dates == [date.fromisoformat(value)]


def test_attendance_invalid_dates_return_validation_error_before_querying_database():
    client, db = attendance_client()
    params = dict(academic_session_id=str(uuid.uuid4()), class_id=str(uuid.uuid4()))
    for value in ['not-a-date', '2026-02-30', '']:
        assert client.get('/school/attendance', params={**params, 'attendance_date': value}).status_code == 422
    db.scalars.assert_not_called()
