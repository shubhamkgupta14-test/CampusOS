from app.modules.certificates.models import Certificate
import uuid
from datetime import date

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.modules.root.models import School
from app.modules.admissions.roll_numbers import ensure_unique_roll

from app.core.deps import DbSession, SchoolAccess
from app.modules.admissions.models import Student, AdmissionApplication
from app.modules.admissions.schemas import StudentCreate, StudentRead
from app.modules.core_setup.models import AcademicSession, Section, SchoolClass
from app.modules.enrollments.models import StudentEnrollment, PromotionAction, ClassMonitor
from sqlalchemy import delete
from app.modules.fees.models import FeePayment
from app.modules.documents.models import StudentDocument

router = APIRouter(prefix="/school/students", tags=["Admissions and students"])
PLACEMENT_FIELDS = {'academic_session_id', 'class_id', 'section_id', 'roll_no', 'status'}


def student_read(student: Student, enrollment: StudentEnrollment) -> StudentRead:
    identity = {key: getattr(student, key) for key in ['id', 'admission_id', 'admission_no', 'full_name', 'gender', 'dob', 'guardian_name', 'guardian_phone']}
    return StudentRead(**identity, enrollment_id=enrollment.id, **{key: getattr(enrollment, key) for key in PLACEMENT_FIELDS})


def display_status(enrollment, session, outcome):
    if outcome:
        return {'PROMOTE': 'PROMOTED', 'DETAIN': 'DETAINED', 'PASS_OUT': 'PASSED_OUT', 'SKIP': 'SKIP'}[outcome]
    if session.is_active and session.end_date >= date.today():
        return enrollment.status.value
    return 'UPCOMING' if session.start_date > date.today() else 'SKIP'


async def student_or_404(db: DbSession, student_id: uuid.UUID, school_id: uuid.UUID) -> Student:
    student = await db.scalar(select(Student).where(Student.id == student_id, Student.school_id == school_id))
    if not student:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Student not found")
    return student


async def validate_placement(payload: StudentCreate, db: DbSession, school_id: uuid.UUID) -> None:
    session = await db.scalar(select(AcademicSession.id).where(AcademicSession.id == payload.academic_session_id, AcademicSession.school_id == school_id))
    school_class = await db.scalar(select(SchoolClass.id).where(SchoolClass.id == payload.class_id, SchoolClass.school_id == school_id))
    section = True if payload.section_id is None else await db.scalar(select(Section.id).where(Section.id == payload.section_id, Section.class_id == payload.class_id, Section.school_id == school_id))
    if not session or not school_class or not section:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Session, class, or section is invalid")


@router.get("", response_model=list[StudentRead])
async def list_students(db: DbSession, user: SchoolAccess, academic_session_id: uuid.UUID | None = None):
    query = select(Student, StudentEnrollment, AcademicSession).join(StudentEnrollment, StudentEnrollment.student_id == Student.id).join(AcademicSession, AcademicSession.id == StudentEnrollment.academic_session_id).where(Student.school_id == user.school_id, StudentEnrollment.school_id == user.school_id)
    if academic_session_id:
        query = query.where(StudentEnrollment.academic_session_id == academic_session_id)
    outcomes = dict((await db.execute(select(PromotionAction.source_enrollment_id, PromotionAction.action).where(PromotionAction.school_id == user.school_id))).all())
    return [student_read(student, enrollment).model_copy(update={'promotion_action': outcomes.get(enrollment.id), 'display_status': display_status(enrollment, session, outcomes.get(enrollment.id))}) for student, enrollment, session in (await db.execute(query.order_by(AcademicSession.start_date.desc(), Student.full_name))).all()]


@router.get('/{student_id}/enrollments', response_model=list[StudentRead])
async def enrollment_history(student_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    student = await student_or_404(db, student_id, user.school_id)
    rows = (await db.execute(select(StudentEnrollment, AcademicSession).join(AcademicSession, AcademicSession.id == StudentEnrollment.academic_session_id).where(StudentEnrollment.school_id == user.school_id, StudentEnrollment.student_id == student_id).order_by(AcademicSession.start_date.desc()))).all()
    outcomes = dict((await db.execute(select(PromotionAction.source_enrollment_id, PromotionAction.action).where(PromotionAction.school_id == user.school_id, PromotionAction.source_enrollment_id.in_([row.id for row, _ in rows])))).all())
    return [student_read(student, enrollment).model_copy(update={'promotion_action': outcomes.get(enrollment.id), 'display_status': display_status(enrollment, session, outcomes.get(enrollment.id))}) for enrollment, session in rows]


@router.post("", response_model=StudentRead, status_code=201)
async def admit_student(payload: StudentCreate, db: DbSession, user: SchoolAccess):
    raise HTTPException(status.HTTP_409_CONFLICT, "Enroll an approved application through Admissions to create a student")


@router.put("/{student_id}", response_model=StudentRead)
async def edit_student(student_id: uuid.UUID, payload: StudentCreate, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    student = await student_or_404(db, student_id, user.school_id)
    enrollment = await db.scalar(select(StudentEnrollment).where(StudentEnrollment.student_id == student_id, StudentEnrollment.school_id == user.school_id, StudentEnrollment.academic_session_id == payload.academic_session_id).with_for_update())
    if not enrollment or (payload.enrollment_id and payload.enrollment_id != enrollment.id):
        raise HTTPException(409, 'Use Session Rollover to enroll this student in another session')
    session = await db.get(AcademicSession, enrollment.academic_session_id)
    historical = await db.scalar(select(PromotionAction.id).where(PromotionAction.school_id == user.school_id, PromotionAction.source_enrollment_id == enrollment.id).limit(1))
    placement_changed = any(getattr(enrollment, key) != getattr(payload, key) for key in PLACEMENT_FIELDS)
    if enrollment.class_id != payload.class_id and await db.scalar(select(FeePayment.id).where(FeePayment.school_id == user.school_id, FeePayment.enrollment_id == enrollment.id).limit(1)):
        raise HTTPException(409, 'Class placement cannot change after fees have been collected')
    if placement_changed and (session.end_date < date.today() or historical):
        raise HTTPException(409, 'Historical enrollment placement is locked')
    await validate_placement(payload, db, user.school_id)
    await ensure_unique_roll(db, user.school_id, payload, exclude_id=student.id)
    if placement_changed:
        await db.execute(delete(ClassMonitor).where(ClassMonitor.school_id == user.school_id, ClassMonitor.enrollment_id == enrollment.id))
    for key, value in payload.model_dump(exclude=PLACEMENT_FIELDS | {'enrollment_id'}).items():
        setattr(student, key, value)
    for key in PLACEMENT_FIELDS:
        setattr(enrollment, key, getattr(payload, key))
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'Student ID or roll number is already assigned. Refresh and choose an available number.') from exc
    await db.refresh(student)
    return student_read(student, enrollment)


@router.delete("/{student_id}", status_code=204)
async def remove_student(student_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    from app.modules.uploads.models import UploadedDocument
    if await db.scalar(select(UploadedDocument.id).where(UploadedDocument.school_id == user.school_id, UploadedDocument.student_id == student_id).limit(1)):
        raise HTTPException(409, 'Remove uploaded documents before deleting this record')
    student = await student_or_404(db, student_id, user.school_id)
    if await db.scalar(select(FeePayment.id).where(FeePayment.school_id == user.school_id, FeePayment.student_id == student.id).limit(1)):
        raise HTTPException(409, 'This student has fee receipts and cannot be permanently deleted')
    if await db.scalar(select(Certificate.id).where(Certificate.school_id==user.school_id,Certificate.student_id==student_id).limit(1)):
        raise HTTPException(409,'This student has issued certificates and cannot be permanently deleted')
    if await db.scalar(select(StudentDocument.id).where(StudentDocument.school_id == user.school_id, StudentDocument.student_id == student.id).limit(1)):
        raise HTTPException(409, 'This student has issued documents and cannot be permanently deleted')
    admission = await db.scalar(select(AdmissionApplication).where(
        AdmissionApplication.school_id == user.school_id,
        AdmissionApplication.student_id == student.id,
    ).with_for_update())
    if admission:
        admission.details = {**(admission.details or {}), 'student_deleted': True, 'deleted_admission_no': student.admission_no}
        admission.student_id = None
        await db.flush()
    await db.delete(student)
    await db.commit()
    return Response(status_code=204)
