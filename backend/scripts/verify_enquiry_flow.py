"""Verify the admission/student boundary using an isolated tenant; remove it afterwards."""
import asyncio
import uuid
from datetime import date, timedelta
from types import SimpleNamespace
from fastapi import HTTPException
from sqlalchemy import delete, update, select
from app import models  # noqa: F401
from app.core.db import SessionLocal, engine
from app.modules.root.models import School
from app.modules.core_setup.models import SchoolClass, AcademicSession
from app.modules.admissions.models import Student, AdmissionApplication
from app.modules.admissions.applications import ApplicationCreate, Transition, create_application, transition, enroll
from app.modules.admissions.schemas import StudentCreate
from app.modules.admissions.profile_schemas import EnrollmentRequest
from app.modules.admissions.router import remove_student, edit_student, student_read, PLACEMENT_FIELDS
from app.modules.enrollments.models import StudentEnrollment
from app.modules.attendance.models import StudentAttendance, AttendanceStatus

async def main():
    school_id = uuid.uuid4()
    user = SimpleNamespace(school_id=school_id)
    async with SessionLocal() as db:
        try:
            school = School(id=school_id, school_code=f'VERIFY-{uuid.uuid4().hex[:8]}', name='Enrollment verification', bundle_code='BASIC', theme_config={})
            db.add(school)
            await db.flush()
            school_class = SchoolClass(school_id=school_id, name='5')
            session = AcademicSession(school_id=school_id, name='Verification session', start_date=date.today(), end_date=date.today() + timedelta(days=90), is_active=True)
            db.add_all([school_class, session])
            await db.commit()
            application = await create_application(ApplicationCreate(student_name='Test Student', target_class_id=school_class.id, guardian_name='Test Guardian', guardian_phone='1234567890'), db, user)
            assert application.status == 'ENQUIRY'
            assert await db.scalar(select(Student.id).where(Student.school_id == school_id)) is None
            await transition(application.id, Transition(status='APPLIED'), db, user)
            await transition(application.id, Transition(status='APPROVED'), db, user)
            payload = StudentCreate(full_name='Test Student', gender='OTHER', dob=date(2015, 1, 1), guardian_name='Test Guardian', guardian_phone='1234567890', academic_session_id=session.id, class_id=school_class.id, section_id=None, roll_no=1)
            enrollment_payload = EnrollmentRequest(**payload.model_dump(), profile={
                'aadhaar': '900000000001', 'father_name': 'Synthetic Father', 'father_aadhaar': '900000000002',
                'mother_name': 'Synthetic Mother', 'mother_aadhaar': '900000000003',
                'emergency_contact_name': 'Synthetic Contact', 'emergency_contact_phone': '9999999999',
            })
            result = await enroll(application.id, enrollment_payload, db, user)
            student = await db.get(Student, result.student_id)
            assert result.status == 'ENROLLED' and student.admission_id == application.id
            enrollment = await db.scalar(select(StudentEnrollment).where(StudentEnrollment.student_id == student.id))
            assert enrollment.section_id is None
            student_read(student, enrollment)
            peer_values = payload.model_dump(exclude=PLACEMENT_FIELDS | {'enrollment_id'})
            peer_values.update(admission_no='VERIFICATION-PEER')
            peer = Student(school_id=school_id, **peer_values)
            db.add(peer)
            await db.flush()
            db.add(StudentEnrollment(school_id=school_id, student_id=peer.id, **{key: getattr(payload, key) for key in PLACEMENT_FIELDS if key != 'roll_no'}, roll_no=2))
            await db.commit()
            await edit_student(student.id, payload.model_copy(update={'admission_no': student.admission_no}), db, user)
            try:
                await edit_student(student.id, payload.model_copy(update={'admission_no': student.admission_no, 'roll_no': 2}), db, user)
                raise AssertionError('Duplicate roll number update succeeded')
            except HTTPException as exc:
                assert exc.status_code == 409
            try:
                await enroll(application.id, enrollment_payload, db, user)
                raise AssertionError('Duplicate enrollment succeeded')
            except HTTPException as exc:
                assert exc.status_code == 409
            attendance = StudentAttendance(school_id=school_id, academic_session_id=session.id, class_id=school_class.id, section_id=None, student_id=student.id, attendance_date=date.today(), status=AttendanceStatus.PRESENT)
            db.add(attendance)
            await db.commit()
            await remove_student(student.id, db, user)
            await db.refresh(application)
            assert application.status == 'ENROLLED' and application.student_id is None
            assert application.details['student_deleted'] is True
            assert await db.scalar(select(Student.id).where(Student.id == student.id)) is None
            assert await db.scalar(select(StudentAttendance.id).where(StudentAttendance.id == attendance.id)) is None
            print('PASS: enquiry/enrollment, duplicate enrollment/roll protection, unchanged roll allowed, student deletion, attendance cascade, admission history retained')
        finally:
            await db.rollback()
            await db.execute(update(Student).where(Student.school_id == school_id).values(admission_id=None))
            await db.execute(update(AdmissionApplication).where(AdmissionApplication.school_id == school_id).values(student_id=None))
            await db.execute(delete(School).where(School.id == school_id))
            await db.commit()
    await engine.dispose()

if __name__ == '__main__':
    asyncio.run(main())
