import asyncio
import re
import uuid
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, Response
from fastapi.responses import FileResponse
from sqlalchemy import select, func
from app.core.config import get_settings
from app.core.deps import DbSession, SchoolAccess
from app.modules.root.models import School
from app.modules.admissions.models import Student
from app.modules.users.models import Teacher
from app.modules.documents.router import require_documents
from app.modules.audit.service import audit
from app.modules.uploads.models import UploadedDocument
from app.modules.uploads.storage import document_path, inspect_file

router = APIRouter(
    prefix="/school/uploaded-documents",
    tags=["Private uploaded documents"],
    dependencies=[Depends(require_documents)],
)
Recipient = Literal["STUDENT", "TEACHER"]
DocumentType = Literal[
    "IDENTITY_PROOF", "PREVIOUS_SCHOOL", "MEDICAL", "QUALIFICATION", "OTHER"
]


def public(row):
    return dict(
        id=str(row.id),
        recipient_type=row.recipient_type,
        student_id=str(row.student_id) if row.student_id else None,
        teacher_id=str(row.teacher_id) if row.teacher_id else None,
        title=row.title,
        document_type=row.document_type,
        original_filename=row.original_filename,
        content_type=row.content_type,
        size_bytes=row.size_bytes,
        uploaded_by=row.uploader_name,
        uploaded_at=row.uploaded_at,
    )


async def recipient(db, user, kind, id):
    model = Student if kind == "STUDENT" else Teacher
    item = await db.scalar(
        select(model).where(model.id == id, model.school_id == user.school_id)
    )
    if not item:
        raise HTTPException(404, "Recipient not found")
    return item


async def owned(db, user, id):
    item = await db.scalar(
        select(UploadedDocument).where(
            UploadedDocument.id == id, UploadedDocument.school_id == user.school_id
        )
    )
    if not item:
        raise HTTPException(404, "Document not found")
    return item


@router.get("")
async def list_uploads(
    db: DbSession,
    user: SchoolAccess,
    recipient_type: Recipient,
    recipient_id: uuid.UUID,
):
    await recipient(db, user, recipient_type, recipient_id)
    column = (
        UploadedDocument.student_id
        if recipient_type == "STUDENT"
        else UploadedDocument.teacher_id
    )
    rows = (
        await db.scalars(
            select(UploadedDocument)
            .where(UploadedDocument.school_id == user.school_id, column == recipient_id)
            .order_by(UploadedDocument.uploaded_at.desc())
        )
    ).all()
    return [public(row) for row in rows]


@router.post("", status_code=201)
async def upload(
    db: DbSession,
    user: SchoolAccess,
    recipient_type: Annotated[Recipient, Form()],
    recipient_id: Annotated[uuid.UUID, Form()],
    title: Annotated[str, Form(min_length=2, max_length=160)],
    document_type: Annotated[DocumentType, Form()],
    file: Annotated[UploadFile, File()],
):
    school = await db.scalar(
        select(School).where(School.id == user.school_id).with_for_update()
    )
    person = await recipient(db, user, recipient_type, recipient_id)
    settings = get_settings()
    maximum = settings.document_upload_max_mb * 1024 * 1024
    raw = bytearray()
    try:
        while chunk := await file.read(65536):
            raw.extend(chunk)
            if len(raw) > maximum:
                raise HTTPException(
                    413,
                    f"Document must be at most {settings.document_upload_max_mb} MB",
                )
    finally:
        await file.close()
    if not raw:
        raise HTTPException(422, "Choose a non-empty document")
    filename = re.sub(
        r"[^\w. ()-]",
        "_",
        (file.filename or "document").replace("\\", "/").split("/")[-1],
    )[:200]
    content_type, suffix = await asyncio.to_thread(inspect_file, raw, filename)
    total = await db.scalar(
        select(func.coalesce(func.sum(UploadedDocument.size_bytes), 0)).where(
            UploadedDocument.school_id == user.school_id
        )
    )
    if total + len(raw) > settings.document_storage_quota_mb * 1024 * 1024:
        raise HTTPException(413, "The school document storage limit has been reached")
    title = title.strip()
    if len(title) < 2:
        raise HTTPException(422, "Document title must contain at least two characters")
    key = uuid.uuid4().hex + suffix
    path = document_path(user.school_id, key)
    await asyncio.to_thread(path.parent.mkdir, parents=True, exist_ok=True)
    item = UploadedDocument(
        school_id=user.school_id,
        recipient_type=recipient_type,
        student_id=recipient_id if recipient_type == "STUDENT" else None,
        teacher_id=recipient_id if recipient_type == "TEACHER" else None,
        title=title,
        document_type=document_type,
        original_filename=filename,
        storage_key=key,
        content_type=content_type,
        size_bytes=len(raw),
        uploaded_by=user.id,
        uploader_name=user.full_name,
    )
    try:
        await asyncio.to_thread(path.write_bytes, raw)
        db.add(item)
        audit(
            db,
            user,
            "Documents",
            "CREATE",
            f"Uploaded {title} for {person.full_name}",
            school.school_code,
        )
        await db.commit()
        await db.refresh(item)
    except Exception:
        await db.rollback()
        await asyncio.to_thread(path.unlink, missing_ok=True)
        raise
    return public(item)


@router.get("/{document_id}/file")
async def download(document_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    item = await owned(db, user, document_id)
    path = document_path(user.school_id, item.storage_key)
    if not path.is_file():
        raise HTTPException(404, "Document file is unavailable")
    return FileResponse(
        path,
        filename=item.original_filename,
        media_type=item.content_type,
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox; default-src 'none'",
        },
    )


@router.delete("/{document_id}", status_code=204)
async def remove(document_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    item = await owned(db, user, document_id)
    path = document_path(user.school_id, item.storage_key)
    school = await db.get(School, user.school_id)
    audit(
        db,
        user,
        "Documents",
        "DELETE",
        f"Removed uploaded document {item.title}",
        school.school_code,
    )
    await db.delete(item)
    await db.commit()
    await asyncio.to_thread(path.unlink, missing_ok=True)
    return Response(status_code=204)
