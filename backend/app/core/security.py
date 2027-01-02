from datetime import UTC, datetime, timedelta
from typing import Any

import uuid
import jwt
from pwdlib import PasswordHash

from app.core.config import get_settings

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, encoded: str) -> bool:
    return password_hash.verify(password, encoded)


def create_access_token(*, user_id: str, role: str, school_id: str | None, mfa_pending: bool = False, mfa_setup_required: bool = False, session_version: int = 0) -> str:
    settings = get_settings()
    expires = datetime.now(UTC) + timedelta(minutes=settings.jwt_expire_minutes)
    payload: dict[str, Any] = {
        "sub": user_id,
        "jti": str(uuid.uuid4()),
        "sv": session_version,
        "role": role,
        "school_id": school_id,
        "exp": expires,
        "iat": datetime.now(UTC),
        "mfa_pending": mfa_pending,
        "mfa_setup_required": mfa_setup_required,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"])
