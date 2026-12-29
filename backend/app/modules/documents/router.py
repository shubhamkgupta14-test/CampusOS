import uuid
from datetime import date
from decimal import Decimal
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, select
from app.core.deps import DbSession, SchoolAccess
from app.modules.root.models import School, SchoolModule, SchoolStatus
from app.modules.admissions.models import Student, StudentResult
from app.modules.enrollments.models import StudentEnrollment
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject
from app.modules.documents.models import StudentDocument


async def require_documents(db: DbSession, user: SchoolAccess):
    if not await db.scalar(select(SchoolModule.school_id).join(School, School.id == SchoolModule.school_id).where(SchoolModule.school_id == user.school_id, SchoolModule.module_code == 'CERTIFICATES', School.status == SchoolStatus.ACTIVE)):
        raise HTTPException(403, 'Student documents are not enabled for this school')


router = APIRouter(prefix='/school/students', tags=['Student documents'], dependencies=[Depends(require_documents)])


class DocumentInput(BaseModel):
    request_id: uuid.UUID
    enrollment_id: uuid.UUID
    kind: Literal['ID_CARD', 'REPORT_CARD', 'BONAFIDE']
    assessment_name: str | None = Field(default=None, min_length=2, max_length=80)
    purpose: str = Field(default='', max_length=500)

    @model_validator(mode='after')
    def assessment_required(self):
        if self.kind == 'REPORT_CARD' and not self.assessment_name:
            raise ValueError('Choose an assessment for the report card')
        return self


def document_read(item):
    return dict(id=str(item.id), kind=item.kind, document_no=item.document_no, created_at=item.created_at, **item.snapshot)


@router.get('/{student_id}/documents')
async def list_documents(student_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    if not await db.scalar(select(Student.id).where(Student.id == student_id, Student.school_id == user.school_id)):
        raise HTTPException(404, 'Student not found')
    rows = (await db.scalars(select(StudentDocument).where(StudentDocument.school_id == user.school_id, StudentDocument.student_id == student_id).order_by(StudentDocument.created_at.desc()))).all()
    return [dict(id=str(item.id), kind=item.kind, document_no=item.document_no, created_at=item.created_at,
        session_name=item.snapshot['session_name'], assessment_name=item.snapshot.get('assessment_name')) for item in rows]


@router.get('/{student_id}/documents/{document_id}')
async def get_document(student_id: uuid.UUID, document_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    item = await db.scalar(select(StudentDocument).where(StudentDocument.id == document_id, StudentDocument.school_id == user.school_id, StudentDocument.student_id == student_id))
    if not item:
        raise HTTPException(404, 'Student document not found')
    return document_read(item)


@router.post('/{student_id}/documents', status_code=201)
async def generate_document(student_id: uuid.UUID, payload: DocumentInput, db: DbSession, user: SchoolAccess):
    school = await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    data = payload.model_dump(mode='json')
    previous = await db.scalar(select(StudentDocument).where(StudentDocument.school_id == user.school_id, StudentDocument.request_id == payload.request_id))
    if previous:
        if previous.student_id != student_id or previous.request_data != data:
            raise HTTPException(409, 'This generation request was already used with different document details')
        return document_read(previous)
    row = (await db.execute(select(Student, StudentEnrollment, AcademicSession, SchoolClass, Section)
        .join(StudentEnrollment, StudentEnrollment.student_id == Student.id)
        .join(AcademicSession, AcademicSession.id == StudentEnrollment.academic_session_id)
        .join(SchoolClass, SchoolClass.id == StudentEnrollment.class_id).outerjoin(Section, Section.id == StudentEnrollment.section_id)
        .where(Student.school_id == user.school_id, Student.id == student_id, StudentEnrollment.school_id == user.school_id, StudentEnrollment.id == payload.enrollment_id))).first()
    if not row:
        raise HTTPException(404, 'Student session enrollment not found')
    student, enrollment, session, school_class, section = row
    snapshot = dict(school_name=school.name, school_code=school.school_code, student_name=student.full_name, admission_no=student.admission_no,
        dob=student.dob.isoformat() if student.dob else None, guardian_name=student.guardian_name, guardian_phone=student.guardian_phone,
        class_name=school_class.name, section_name=section.name if section else None, roll_no=enrollment.roll_no, session_name=session.name,
        issued_on=date.today().isoformat(), issued_by=user.full_name, assessment_name=payload.assessment_name if payload.kind == 'REPORT_CARD' else None,
        purpose=payload.purpose, remarks=enrollment.remarks, results=[], total_obtained=None, total_maximum=None, percentage=None)
    if payload.kind == 'REPORT_CARD':
        scores = (await db.execute(select(StudentResult, Subject.name).join(Subject, Subject.id == StudentResult.subject_id)
            .where(StudentResult.school_id == user.school_id, StudentResult.enrollment_id == enrollment.id, StudentResult.assessment_name == payload.assessment_name).order_by(Subject.name))).all()
        if not scores:
            raise HTTPException(409, 'No subject results exist for this assessment. Record results before generating a report card.')
        total = sum((item.marks_obtained for item, _ in scores), Decimal(0))
        maximum = sum((item.maximum_marks for item, _ in scores), Decimal(0))
        snapshot.update(results=[dict(subject_name=name, marks_obtained=str(item.marks_obtained), maximum_marks=str(item.maximum_marks), remarks=item.remarks) for item, name in scores],
            total_obtained=str(total), total_maximum=str(maximum), percentage=str(round(total / maximum * 100, 2)))
    sequence = (await db.scalar(select(func.max(StudentDocument.sequence_no)).where(StudentDocument.school_id == user.school_id)) or 0) + 1
    item = StudentDocument(school_id=user.school_id, student_id=student_id, enrollment_id=enrollment.id, kind=payload.kind,
        document_no=f'{school.school_code}-DOC-{date.today().year}-{sequence:05d}', sequence_no=sequence, request_id=payload.request_id, request_data=data, snapshot=snapshot)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return document_read(item)
