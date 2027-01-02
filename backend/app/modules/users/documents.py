from app.core.permissions import can_read_document
import uuid
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from app.core.deps import DbSession, SchoolAccess
from app.modules.documents.router import require_documents
from app.modules.users.router import teacher_or_404

router = APIRouter(
    prefix="/school/teachers",
    tags=["Teacher documents"],
    dependencies=[Depends(require_documents)],
)


class TeacherDocumentInput(BaseModel):
    request_id: uuid.UUID
    kind: Literal["ID_CARD", "EMPLOYMENT_CERTIFICATE"]


def document_read(item):
    return dict(
        id=str(item.id),
        kind=item.certificate_type,
        document_no=item.certificate_no,
        created_at=item.issued_at,
        **item.snapshot_data,
    )


@router.get("/{teacher_id}/documents")
async def list_documents(teacher_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    if user.role == "FEE_COLLECTOR":
        raise HTTPException(403, "Teacher documents are unavailable to fee collectors")
    from app.modules.certificates.models import Certificate

    await teacher_or_404(db, teacher_id, user.school_id)
    rows = (
        await db.scalars(
            select(Certificate)
            .where(
                Certificate.school_id == user.school_id,
                Certificate.teacher_id == teacher_id,
            )
            .order_by(Certificate.issued_at.desc())
        )
    ).all()
    return [
        dict(
            id=str(row.id),
            kind=row.certificate_type,
            document_no=row.certificate_no,
            created_at=row.issued_at,
        )
        for row in rows
        if can_read_document(user.role, row.certificate_type)
    ]


@router.get("/{teacher_id}/documents/{document_id}")
async def get_document(
    teacher_id: uuid.UUID, document_id: uuid.UUID, db: DbSession, user: SchoolAccess
):
    from app.modules.certificates.models import Certificate

    if user.role == "FEE_COLLECTOR":
        raise HTTPException(403, "Teacher documents are unavailable to fee collectors")
    row = await db.scalar(
        select(Certificate).where(
            Certificate.school_id == user.school_id,
            Certificate.teacher_id == teacher_id,
            Certificate.id == document_id,
        )
    )
    if not row:
        raise HTTPException(404, "Teacher document not found")
    if not can_read_document(user.role, row.certificate_type):
        raise HTTPException(403, "Document access is not permitted for this role")
    return document_read(row)


async def require_teacher_issuer(user: SchoolAccess):
    if user.role not in {"GLOBAL_ADMIN", "ACADEMIC_CONTROLLER", "OFFICE_CLERK"}:
        raise HTTPException(403, "Teacher documents require a school administrator")


@router.post(
    "/{teacher_id}/documents",
    status_code=201,
    dependencies=[Depends(require_teacher_issuer)],
)
async def generate_document(
    teacher_id: uuid.UUID,
    payload: TeacherDocumentInput,
    db: DbSession,
    user: SchoolAccess,
):
    from app.modules.certificates.router import IssueCertificate, issue_certificate

    result = await issue_certificate(
        IssueCertificate(
            request_id=payload.request_id,
            recipient_type="TEACHER",
            teacher_id=teacher_id,
            certificate_type=payload.kind,
        ),
        db,
        user,
    )
    return dict(
        id=result["id"],
        kind=result["certificate_type"],
        document_no=result["certificate_no"],
        created_at=result["issued_at"],
        **result["snapshot_data"],
    )
