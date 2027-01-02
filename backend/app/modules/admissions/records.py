"""Tenant-scoped student profiles, family links and session result records."""
import uuid
from decimal import Decimal
from datetime import date

from fastapi import APIRouter, HTTPException, Response
from pydantic import ValidationError
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError

from app.core.deps import DbSession, SchoolAccess
from app.modules.admissions.models import Student, StudentResult
from app.modules.admissions.profile_schemas import AcademicRemarks, EnrollmentProfile, ResultInput, StudentProfileUpdate, AssessmentInput
from app.modules.admissions.router import display_status, student_or_404
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject, ClassSubject
from app.modules.enrollments.models import StudentEnrollment, PromotionAction
from app.modules.root.models import School

router = APIRouter(prefix='/school/students', tags=['Student records'])
REQUIRED_PROFILE = ('aadhaar', 'father_name', 'father_aadhaar', 'mother_name', 'emergency_contact_name', 'emergency_contact_phone')


async def student_enrollments(db, school_id, student_id):
    return (await db.execute(select(StudentEnrollment, AcademicSession, SchoolClass, Section)
        .join(AcademicSession, AcademicSession.id == StudentEnrollment.academic_session_id)
        .join(SchoolClass, SchoolClass.id == StudentEnrollment.class_id)
        .outerjoin(Section, Section.id == StudentEnrollment.section_id)
        .where(StudentEnrollment.school_id == school_id, StudentEnrollment.student_id == student_id)
        .order_by(AcademicSession.start_date.desc()))).all()


async def sibling_records(db, student):
    parents = {student.profile_data.get(key) for key in ('father_aadhaar', 'mother_aadhaar')} - {None, ''}
    if not parents:
        return []
    siblings = (await db.scalars(select(Student).where(Student.school_id == student.school_id, Student.id != student.id,
        or_(Student.profile_data['father_aadhaar'].as_string().in_(parents), Student.profile_data['mother_aadhaar'].as_string().in_(parents)))
        .order_by(Student.full_name))).all()
    result = []
    for sibling in siblings:
        enrollments = await student_enrollments(db, student.school_id, sibling.id)
        current = next((row for row in enrollments if row[1].is_active and row[1].end_date >= date.today()), enrollments[0] if enrollments else None)
        result.append(dict(id=str(sibling.id), full_name=sibling.full_name, admission_no=sibling.admission_no,
            class_name=current[2].name if current else None, section_name=current[3].name if current and current[3] else None,
            session_name=current[1].name if current else None))
    return result


@router.get('/{student_id}')
async def get_student_profile(student_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    student = await student_or_404(db, student_id, user.school_id)
    history = await student_enrollments(db, user.school_id, student_id)
    outcomes = dict((await db.execute(select(PromotionAction.source_enrollment_id, PromotionAction.action)
        .where(PromotionAction.school_id == user.school_id, PromotionAction.source_enrollment_id.in_([row.id for row, *_ in history])))).all())
    scores = (await db.execute(select(StudentResult, Subject.name).join(Subject, Subject.id == StudentResult.subject_id)
        .join(StudentEnrollment, StudentEnrollment.id == StudentResult.enrollment_id)
        .where(StudentResult.school_id == user.school_id, StudentEnrollment.student_id == student.id, StudentEnrollment.school_id == user.school_id)
        .order_by(StudentResult.assessment_name, Subject.name))).all()
    assessment_names = {enrollment.id: sorted({result.assessment_name for result, _ in scores if result.enrollment_id == enrollment.id}) for enrollment, *_ in history} if getattr(user, 'role', 'GLOBAL_ADMIN') != 'FEE_COLLECTOR' else {}
    if getattr(user, 'role', 'GLOBAL_ADMIN') in {'OFFICE_CLERK', 'FEE_COLLECTOR'}:
        scores = []
    enrollments = []
    for enrollment, session, school_class, section in history:
        results = [dict(id=str(item.id), enrollment_id=str(item.enrollment_id), subject_id=str(item.subject_id), subject_name=name,
            assessment_name=item.assessment_name, marks_obtained=str(item.marks_obtained), maximum_marks=str(item.maximum_marks), remarks=item.remarks)
            for item, name in scores if item.enrollment_id == enrollment.id]
        obtained = sum((Decimal(item['marks_obtained']) for item in results), Decimal(0))
        maximum = sum((Decimal(item['maximum_marks']) for item in results), Decimal(0))
        enrollments.append(dict(id=str(enrollment.id), academic_session_id=str(session.id), session_name=session.name,
            start_date=session.start_date, end_date=session.end_date, is_active=session.is_active and session.end_date >= date.today(),
            class_id=str(school_class.id), class_name=school_class.name, section_id=str(section.id) if section else None,
            section_name=section.name if section else None, roll_no=enrollment.roll_no,
            status=display_status(enrollment, session, outcomes.get(enrollment.id)), remarks=enrollment.remarks, results=results, assessment_names=assessment_names.get(enrollment.id, []),
            marks_obtained=str(obtained) if results else None, maximum_marks=str(maximum) if results else None,
            percentage=str(round(obtained / maximum * 100, 2)) if maximum else None))
    return dict(id=str(student.id), admission_no=student.admission_no, full_name=student.full_name,
        gender=student.gender, dob=student.dob, guardian_name=student.guardian_name, guardian_phone=student.guardian_phone,
        profile={key: ('********' + value[-4:] if key.endswith('aadhaar') and value and getattr(user, 'role', 'GLOBAL_ADMIN') not in {'GLOBAL_ADMIN', 'OFFICE_CLERK'} else value) for key, value in student.profile_data.items()}, profile_complete=all(student.profile_data.get(key) for key in REQUIRED_PROFILE),
        enrollments=enrollments, siblings=await sibling_records(db, student))


@router.patch('/{student_id}/profile')
async def update_student_profile(student_id: uuid.UUID, payload: StudentProfileUpdate, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    student = await student_or_404(db, student_id, user.school_id)
    if all(student.profile_data.get(key) for key in REQUIRED_PROFILE):
        try:
            EnrollmentProfile.model_validate(payload.profile.model_dump())
        except ValidationError as exc:
            raise HTTPException(422, 'Student and parent Aadhaar, parent names and emergency contact must remain complete and valid') from exc
    if payload.profile.aadhaar and await db.scalar(select(Student.id).where(Student.school_id == user.school_id, Student.id != student.id,
        Student.profile_data['aadhaar'].as_string() == payload.profile.aadhaar)):
        raise HTTPException(409, 'A student with this Aadhaar is already enrolled in this school')
    for key, value in payload.model_dump(exclude={'profile'}).items():
        setattr(student, key, value)
    student.profile_data = payload.profile.model_dump(mode='json')
    await db.commit()
    return await get_student_profile(student_id, db, user)


async def owned_enrollment(student_id, enrollment_id, db, user):
    await student_or_404(db, student_id, user.school_id)
    enrollment = await db.scalar(select(StudentEnrollment).where(StudentEnrollment.id == enrollment_id,
        StudentEnrollment.school_id == user.school_id, StudentEnrollment.student_id == student_id))
    if not enrollment:
        raise HTTPException(404, 'Student session enrollment not found')
    return enrollment


@router.patch('/{student_id}/enrollments/{enrollment_id}/remarks', status_code=204)
async def update_remarks(student_id: uuid.UUID, enrollment_id: uuid.UUID, payload: AcademicRemarks, db: DbSession, user: SchoolAccess):
    enrollment = await owned_enrollment(student_id, enrollment_id, db, user)
    enrollment.remarks = payload.remarks
    await db.commit()
    return Response(status_code=204)


@router.post('/{student_id}/results', status_code=201)
async def record_result(student_id: uuid.UUID, payload: ResultInput, db: DbSession, user: SchoolAccess):
    return await save_result(student_id, payload, db, user)


@router.put('/{student_id}/results/{result_id}')
async def edit_result(student_id: uuid.UUID, result_id: uuid.UUID, payload: ResultInput, db: DbSession, user: SchoolAccess):
    return await save_result(student_id, payload, db, user, result_id)


async def save_result(student_id, payload, db, user, result_id=None):
    enrollment = await owned_enrollment(student_id, payload.enrollment_id, db, user)
    await require_class_subjects(db, user.school_id, enrollment, {payload.subject_id})
    if not await db.scalar(select(Subject.id).where(Subject.id == payload.subject_id, Subject.school_id == user.school_id)):
        raise HTTPException(404, 'Subject not found')
    if result_id:
        item = await owned_result(student_id, result_id, db, user)
        for key, value in payload.model_dump().items():
            setattr(item, key, value)
    else:
        db.add(StudentResult(school_id=user.school_id, **payload.model_dump()))
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'This subject already has a result for that assessment in this session') from exc
    return {'saved': True}


async def owned_result(student_id, result_id, db, user):
    result = await db.scalar(select(StudentResult).join(StudentEnrollment, StudentEnrollment.id == StudentResult.enrollment_id)
        .where(StudentResult.id == result_id, StudentResult.school_id == user.school_id,
            StudentEnrollment.school_id == user.school_id, StudentEnrollment.student_id == student_id))
    if not result:
        raise HTTPException(404, 'Result not found')
    return result


@router.delete('/{student_id}/results/{result_id}', status_code=204)
async def delete_result(student_id: uuid.UUID, result_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    await db.delete(await owned_result(student_id, result_id, db, user))
    await db.commit()
    return Response(status_code=204)


async def require_class_subjects(db, school_id, enrollment, requested):
    assigned = set((await db.scalars(select(ClassSubject.subject_id).where(ClassSubject.school_id == school_id, ClassSubject.academic_session_id == enrollment.academic_session_id, ClassSubject.class_id == enrollment.class_id))).all())
    if not assigned or not requested.issubset(assigned):
        raise HTTPException(422, 'Results must use subjects assigned to this class and session')
    return assigned


@router.get('/{student_id}/results/entry')
async def result_entry(student_id: uuid.UUID, enrollment_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    enrollment = await owned_enrollment(student_id, enrollment_id, db, user)
    subjects = (await db.execute(select(Subject.id, Subject.name, Subject.code).join(ClassSubject, ClassSubject.subject_id == Subject.id).where(Subject.school_id == user.school_id, ClassSubject.school_id == user.school_id, ClassSubject.class_id == enrollment.class_id, ClassSubject.academic_session_id == enrollment.academic_session_id).order_by(Subject.name))).all()
    return {'subjects': [dict(id=str(id), name=name, code=code) for id, name, code in subjects]}


@router.post('/{student_id}/results/batch')
async def save_assessment(student_id: uuid.UUID, payload: AssessmentInput, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    enrollment = await owned_enrollment(student_id, payload.enrollment_id, db, user)
    subject_ids = {row.subject_id for row in payload.results}
    assigned = await require_class_subjects(db, user.school_id, enrollment, subject_ids)
    if assigned != subject_ids:
        raise HTTPException(422, 'Enter one result for every subject assigned to this class')
    existing = {row.subject_id: row for row in (await db.scalars(select(StudentResult).where(StudentResult.school_id == user.school_id, StudentResult.enrollment_id == enrollment.id, StudentResult.assessment_name == payload.assessment_name))).all()}
    for row in payload.results:
        item = existing.get(row.subject_id)
        if item:
            item.maximum_marks, item.marks_obtained, item.remarks = row.maximum_marks, row.marks_obtained, row.remarks
        else:
            db.add(StudentResult(school_id=user.school_id, enrollment_id=enrollment.id, assessment_name=payload.assessment_name, **row.model_dump()))
    await db.commit()
    return {'saved': len(payload.results)}
