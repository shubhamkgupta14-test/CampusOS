import uuid
from datetime import date
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from app.core.deps import DbSession, SchoolAccess
from app.core.permissions import can_issue_document, can_read_document
from app.modules.root.models import School, SchoolModule, SchoolStatus
from app.modules.admissions.models import Student
from app.modules.enrollments.models import StudentEnrollment


async def require_documents(db: DbSession, user: SchoolAccess):
    if not await db.scalar(
        select(SchoolModule.school_id)
        .join(School, School.id == SchoolModule.school_id)
        .where(
            SchoolModule.school_id == user.school_id,
            SchoolModule.module_code == "CERTIFICATES",
            School.status == SchoolStatus.ACTIVE,
        )
    ):
        raise HTTPException(403, "Student documents are not enabled for this school")


router = APIRouter(
    prefix="/school/students",
    tags=["Student documents"],
    dependencies=[Depends(require_documents)],
)


class DocumentInput(BaseModel):
    request_id: uuid.UUID
    enrollment_id: uuid.UUID
    kind: Literal["ID_CARD", "REPORT_CARD", "BONAFIDE"]
    assessment_name: str | None = Field(default=None, min_length=2, max_length=80)
    purpose: str = Field(default="", max_length=500)
    issue_date: date | None = None

    @model_validator(mode="after")
    def assessment_required(self):
        if self.kind == "REPORT_CARD" and not self.assessment_name:
            raise ValueError("Choose an assessment for the report card")
        return self


def document_read(item):
    return dict(
        id=str(item.id),
        kind=item.certificate_type,
        document_no=item.certificate_no,
        created_at=item.issued_at,
        **item.snapshot_data,
    )


@router.get("/{student_id}/documents")
async def list_documents(student_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    from app.modules.certificates.models import Certificate

    if not await db.scalar(
        select(Student.id).where(
            Student.id == student_id, Student.school_id == user.school_id
        )
    ):
        raise HTTPException(404, "Student not found")
    rows = (
        await db.scalars(
            select(Certificate)
            .where(
                Certificate.school_id == user.school_id,
                Certificate.student_id == student_id,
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
            session_name=row.snapshot_data.get("session_name", "-"),
            assessment_name=row.snapshot_data.get("assessment_name"),
        )
        for row in rows
        if can_read_document(user.role, row.certificate_type)
    ]


@router.get("/{student_id}/documents/{document_id}")
async def get_document(
    student_id: uuid.UUID, document_id: uuid.UUID, db: DbSession, user: SchoolAccess
):
    from app.modules.certificates.models import Certificate

    row = await db.scalar(
        select(Certificate).where(
            Certificate.school_id == user.school_id,
            Certificate.student_id == student_id,
            Certificate.id == document_id,
        )
    )
    if not row:
        raise HTTPException(404, "Student document not found")
    if not can_read_document(user.role, row.certificate_type):
        raise HTTPException(403,"Fee receipt access is not permitted for this role")
    if not can_read_document(user.role, row.certificate_type):
        raise HTTPException(403, "Document access is not permitted for this role")
    return document_read(row)


async def authorized_student_issue(payload: DocumentInput, user: SchoolAccess):
    if not can_issue_document(user.role, "STUDENT", payload.kind):
        raise HTTPException(403, "Your role cannot generate this student document type")
    return payload


@router.post("/{student_id}/documents", status_code=201)
async def generate_document(
    student_id: uuid.UUID,
    payload: Annotated[DocumentInput, Depends(authorized_student_issue)],
    db: DbSession,
    user: SchoolAccess,
):
    from app.modules.certificates.router import IssueCertificate, issue_certificate

    enrollment = await db.scalar(
        select(StudentEnrollment).where(
            StudentEnrollment.school_id == user.school_id,
            StudentEnrollment.student_id == student_id,
            StudentEnrollment.id == payload.enrollment_id,
        )
    )
    if not enrollment:
        raise HTTPException(404, "Student enrollment not found")
    result = await issue_certificate(
        IssueCertificate(
            request_id=payload.request_id,
            recipient_type="STUDENT",
            student_id=student_id,
            academic_session_id=enrollment.academic_session_id,
            certificate_type=payload.kind,
            purpose=payload.purpose,
            issue_date=payload.issue_date,
            assessment_name=payload.assessment_name,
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
