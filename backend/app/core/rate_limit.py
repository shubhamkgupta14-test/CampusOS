from hashlib import sha256

from fastapi import HTTPException, status

from app.core.config import get_settings
from app.core.redis import redis_client


def attempt_key(scope: str, identity: str, ip_address: str) -> str:
    digest = sha256(f"{identity.lower()}|{ip_address}".encode()).hexdigest()
    return f"auth:attempts:{scope}:{digest}"


async def ensure_allowed(key: str) -> None:
    try:
        value = await redis_client.get(key)
        if value is not None and int(value) >= get_settings().auth_rate_limit_attempts:
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many failed attempts. Try again later.")
    except HTTPException:
        raise
    except Exception:
        if get_settings().app_env != 'development':
            raise HTTPException(503, 'Sign-in protection is temporarily unavailable') from None


async def record_failure(key: str) -> None:
    try:
        count = await redis_client.incr(key)
        if count == 1:
            await redis_client.expire(key, get_settings().auth_rate_limit_window_seconds)
    except Exception:
        if get_settings().app_env != 'development':
            raise HTTPException(503, 'Sign-in protection is temporarily unavailable') from None


async def clear_failures(key: str) -> None:
    try:
        await redis_client.delete(key)
    except Exception:
        return
