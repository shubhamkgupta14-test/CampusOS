import uuid
from datetime import date
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from app.core.deps import DbSession, SchoolAccess
from app.modules.documents.router import require_documents
from app.modules.root.models import School
from app.modules.users.models import TeacherDocument
from app.modules.users.router import teacher_or_404

router = APIRouter(prefix='/school/teachers', tags=['Teacher documents'], dependencies=[Depends(require_documents)])


class TeacherDocumentInput(BaseModel):
    request_id: uuid.UUID
    kind: Literal['ID_CARD', 'EMPLOYMENT_CERTIFICATE']


def document_read(item):
    return dict(id=str(item.id), kind=item.kind, document_no=item.document_no, created_at=item.created_at, **item.snapshot)


@router.get('/{teacher_id}/documents')
async def list_documents(teacher_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    await teacher_or_404(db, teacher_id, user.school_id)
    items = (await db.scalars(select(TeacherDocument).where(TeacherDocument.school_id == user.school_id, TeacherDocument.teacher_id == teacher_id).order_by(TeacherDocument.created_at.desc()))).all()
    return [dict(id=str(item.id), kind=item.kind, document_no=item.document_no, created_at=item.created_at) for item in items]


@router.get('/{teacher_id}/documents/{document_id}')
async def get_document(teacher_id: uuid.UUID, document_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    item = await db.scalar(select(TeacherDocument).where(TeacherDocument.school_id == user.school_id, TeacherDocument.teacher_id == teacher_id, TeacherDocument.id == document_id))
    if not item:
        raise HTTPException(404, 'Teacher document not found')
    return document_read(item)


@router.post('/{teacher_id}/documents', status_code=201)
async def generate_document(teacher_id: uuid.UUID, payload: TeacherDocumentInput, db: DbSession, user: SchoolAccess):
    school = await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    existing = await db.scalar(select(TeacherDocument).where(TeacherDocument.school_id == user.school_id, TeacherDocument.request_id == payload.request_id))
    if existing:
        if existing.teacher_id != teacher_id or existing.kind != payload.kind:
            raise HTTPException(409, 'This generation request was already used for another document')
        return document_read(existing)
    teacher = await teacher_or_404(db, teacher_id, user.school_id)
    profile = teacher.profile_data or {}
    sequence = (await db.scalar(select(func.max(TeacherDocument.sequence_no)).where(TeacherDocument.school_id == user.school_id)) or 0) + 1
    snapshot = dict(school_name=school.name, teacher_name=teacher.full_name, employee_code=teacher.employee_code, email=teacher.email,
        phone=teacher.phone, designation=profile.get('designation'), joining_date=profile.get('joining_date'), issued_on=date.today().isoformat(), issued_by=user.full_name)
    item = TeacherDocument(school_id=user.school_id, teacher_id=teacher_id, kind=payload.kind, sequence_no=sequence,
        document_no=f'{school.school_code}-STAFF-{date.today().year}-{sequence:05d}', request_id=payload.request_id, snapshot=snapshot)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return document_read(item)
