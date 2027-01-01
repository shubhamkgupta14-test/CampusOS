import uuid
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, delete
from app.core.deps import DbSession, SchoolAccess
from app.core.permissions import allowed
from app.modules.core_setup.models import (
    AcademicSession,
    SchoolClass,
    Subject,
    ClassSubject,
)
from app.modules.root.models import School
from app.modules.timetable.models import TimetableSlot

router = APIRouter(prefix="/school/setup/classes", tags=["Class subjects"])


class Assignment(BaseModel):
    academic_session_id: uuid.UUID
    subject_ids: list[uuid.UUID] = Field(max_length=100)


@router.get("/subject-assignments")
async def list_assignments(
    db: DbSession, user: SchoolAccess, academic_session_id: uuid.UUID
):
    if not allowed(user.role, "subjects"):
        raise HTTPException(403, "Subjects access is required")
    rows = (
        await db.scalars(
            select(ClassSubject).where(
                ClassSubject.school_id == user.school_id,
                ClassSubject.academic_session_id == academic_session_id,
            )
        )
    ).all()
    groups = {}
    for row in rows:
        groups.setdefault(str(row.class_id), []).append(str(row.subject_id))
    return [dict(class_id=key, subject_ids=values) for key, values in groups.items()]


@router.put("/{class_id}/subjects")
async def assign_subjects(
    class_id: uuid.UUID, payload: Assignment, db: DbSession, user: SchoolAccess
):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    for model, key in [
        (SchoolClass, class_id),
        (AcademicSession, payload.academic_session_id),
    ]:
        if not await db.scalar(
            select(model.id).where(model.id == key, model.school_id == user.school_id)
        ):
            raise HTTPException(404, "Class or session not found")
    ids = set(payload.subject_ids)
    if len(ids) != len(payload.subject_ids):
        raise HTTPException(422, "Choose each subject once")
    found = set(
        (
            await db.scalars(
                select(Subject.id).where(
                    Subject.school_id == user.school_id, Subject.id.in_(ids)
                )
            )
        ).all()
    )
    if found != ids:
        raise HTTPException(400, "Choose subjects from this school")
    scheduled = set(
        (
            await db.scalars(
                select(TimetableSlot.subject_id).where(
                    TimetableSlot.school_id == user.school_id,
                    TimetableSlot.class_id == class_id,
                    TimetableSlot.academic_session_id == payload.academic_session_id,
                )
            )
        ).all()
    )
    if scheduled - ids:
        raise HTTPException(
            409, "Remove scheduled lessons before unassigning their subjects"
        )
    previous_codes = (
        await db.scalars(
            select(Subject.code)
            .join(ClassSubject, ClassSubject.subject_id == Subject.id)
            .where(
                ClassSubject.school_id == user.school_id,
                ClassSubject.class_id == class_id,
                ClassSubject.academic_session_id == payload.academic_session_id,
                Subject.school_id == user.school_id,
            )
            .order_by(Subject.code)
        )
    ).all()
    await db.execute(
        delete(ClassSubject).where(
            ClassSubject.school_id == user.school_id,
            ClassSubject.class_id == class_id,
            ClassSubject.academic_session_id == payload.academic_session_id,
        )
    )
    db.add_all(
        ClassSubject(
            school_id=user.school_id,
            class_id=class_id,
            academic_session_id=payload.academic_session_id,
            subject_id=key,
        )
        for key in ids
    )
    from app.modules.audit.service import audit

    school_class = await db.get(SchoolClass, class_id)
    school = await db.get(School, user.school_id)
    codes = (
        await db.scalars(
            select(Subject.code)
            .where(Subject.school_id == user.school_id, Subject.id.in_(ids))
            .order_by(Subject.code)
        )
    ).all()
    audit(
        db,
        user,
        "Classes",
        "UPDATE",
        f"Assigned {len(ids)} subjects to Class {school_class.name}",
        school.school_code,
        changes={
            "old": {"Subjects": list(previous_codes)},
            "new": {"Class": school_class.name, "Subjects": list(codes)},
        },
    )
    await db.commit()
    return {"assigned": len(ids)}
