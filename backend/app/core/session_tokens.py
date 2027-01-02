"""Revocation for both cookie and bearer sessions, retained until JWT expiry."""

import hashlib
import time
import jwt
from fastapi import HTTPException
from redis.exceptions import RedisError
from app.core.redis import redis_client
from app.core.security import decode_access_token


def session_key(token):
    payload = decode_access_token(token)
    identity = str(payload["sub"]) + ":" + str(payload["jti"]) if payload.get("jti") else token
    return "session:revoked:" + hashlib.sha256(identity.encode()).hexdigest()


async def require_live_session(token):
    try:
        if await redis_client.exists(session_key(token)):
            raise HTTPException(401, "Session has ended. Sign in again")
    except RedisError as exc:
        raise HTTPException(
            503, "Session verification is temporarily unavailable"
        ) from exc


async def revoke_session(token):
    if not token:
        return
    try:
        payload = decode_access_token(token)
    except jwt.InvalidTokenError:
        return
    remaining = max(1, int(payload["exp"] - time.time()) + 1)
    try:
        await redis_client.set(session_key(token), "1", ex=remaining)
    except RedisError as exc:
        raise HTTPException(503, "Session service is temporarily unavailable") from exc
