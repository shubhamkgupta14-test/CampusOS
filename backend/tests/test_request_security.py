import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException, Response

from app.core.security import create_access_token, decode_access_token, hash_password
from app.modules.profile.schemas import InitialPassword
from app.modules.profile.router import set_initial_password, skip_mfa


def test_each_session_has_a_unique_id_and_password_version():
    first = create_access_token(user_id="user", school_id="school", role="VIEWER", session_version=3)
    second = create_access_token(user_id="user", school_id="school", role="VIEWER", session_version=3)
    assert first != second
    assert decode_access_token(first)["sv"] == 3
    assert decode_access_token(first)["jti"] != decode_access_token(second)["jti"]


@pytest.mark.asyncio
async def test_initial_password_replaces_temporary_password_and_rotates_session():
    user = SimpleNamespace(id=uuid.uuid4(), school_id=uuid.uuid4(), must_set_password=True, password_hash=hash_password("Temporary-123"), session_version=4)
    db = SimpleNamespace(get=AsyncMock(return_value=user), commit=AsyncMock())
    current = SimpleNamespace(id=user.id, role="OFFICE_CLERK", mfa_setup_required=True)
    response = Response()
    await set_initial_password(InitialPassword(new_password="Permanent-123"), response, db, current)
    assert user.session_version == 5 and not user.must_set_password
    cookie = response.headers["set-cookie"]
    claims = decode_access_token(cookie.split("=",1)[1].split(";",1)[0])
    assert claims["sv"] == 5 and claims["mfa_setup_required"]
    db.commit.assert_awaited_once()
    with pytest.raises(HTTPException) as error:
        await set_initial_password(InitialPassword(new_password="Another-123"), Response(), db, current)
    assert error.value.status_code == 409


@pytest.mark.asyncio
@pytest.mark.parametrize("environment", ["test", "production"])
async def test_mfa_cannot_be_skipped_outside_development(monkeypatch, environment):
    monkeypatch.setattr("app.core.config.get_settings", lambda: SimpleNamespace(app_env=environment))
    db = SimpleNamespace(get=AsyncMock())
    with pytest.raises(HTTPException) as error:
        await skip_mfa(db, SimpleNamespace())
    assert error.value.status_code == 403
    db.get.assert_not_awaited()


@pytest.mark.asyncio
async def test_auth_rate_limits_fail_closed_outside_development(monkeypatch):
    from app.core import rate_limit
    monkeypatch.setattr(rate_limit, "get_settings", lambda: SimpleNamespace(app_env="production"))
    monkeypatch.setattr(rate_limit.redis_client,"get",AsyncMock(side_effect=ConnectionError))
    with pytest.raises(HTTPException) as error:
        await rate_limit.ensure_allowed("test-key")
    assert error.value.status_code == 503
