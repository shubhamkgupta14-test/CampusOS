"""Browser origin protection, bounded uploads and private response headers."""

from urllib.parse import urlsplit
from starlette.responses import JSONResponse
from starlette.exceptions import HTTPException
from app.core.config import get_settings


class RequestSecurity:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = {
            key.lower(): value.decode("latin-1")
            for key, value in scope.get("headers", [])
        }
        settings = get_settings()
        unsafe = scope["method"] not in {"GET", "HEAD", "OPTIONS"}
        origin = headers.get(b"origin")
        host = headers.get(b"host", "")
        trusted = set(settings.allowed_origins) | {scope["scheme"] + "://" + host}
        if unsafe:
            if origin and origin not in trusted:
                return await JSONResponse(
                    {"detail": "Request origin is not allowed"}, status_code=403
                )(scope, receive, send)
            if not origin and headers.get(b"sec-fetch-site") == "cross-site":
                return await JSONResponse(
                    {"detail": "Cross-site requests are not allowed"}, status_code=403
                )(scope, receive, send)
            referer = headers.get(b"referer")
            if not origin and referer:
                parsed = urlsplit(referer)
                if parsed.scheme + "://" + parsed.netloc not in trusted:
                    return await JSONResponse(
                        {"detail": "Request origin is not allowed"}, status_code=403
                    )(scope, receive, send)
        upload = (
            scope.get("path") == "/api/v1/school/uploaded-documents"
            and scope["method"] == "POST"
        )
        maximum = ((settings.document_upload_max_mb + 1) if upload else 4) * 1024 * 1024
        if scope.get("path") in {"/api/v1/migration/validate", "/api/v1/migration/commit"}:
            maximum = 9 * 1024 * 1024
        if unsafe:
            try:
                if int(headers.get(b"content-length", "0")) > maximum:
                    return await JSONResponse(
                        {"detail": "Upload request is too large"}, status_code=413
                    )(scope, receive, send)
            except ValueError:
                return await JSONResponse(
                    {"detail": "Invalid request size"}, status_code=400
                )(scope, receive, send)
        received = 0

        async def bounded_receive():
            nonlocal received
            message = await receive()
            if unsafe and message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > maximum:
                    raise HTTPException(413, "Upload request is too large")
            return message

        async def secure_send(message):
            if message["type"] == "http.response.start":
                values = list(message.get("headers", []))
                existing = {key.lower() for key, _ in values}
                for key, value in [
                    (b"x-content-type-options", b"nosniff"),
                    (b"referrer-policy", b"same-origin"),
                    (b"cache-control", b"no-store"),
                ]:
                    if key not in existing:
                        values.append((key, value))
                message = {**message, "headers": values}
            await send(message)

        await self.app(scope, bounded_receive, secure_send)
