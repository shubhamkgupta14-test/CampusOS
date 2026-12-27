"""Database-backed rollover verification; cleans up its isolated tenants."""
import asyncio
import uuid
from datetime import date, timedelta
from types import SimpleNamespace
from unittest.mock import patch
from fastapi import HTTPException
from sqlalchemy import delete, select, func, inspect
from app import models  # noqa: F401
from app.core.db import SessionLocal, engine
from app.modules.root.models import School
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section
from app.modules.admissions.models import Student, StudentStatus
from app.modules.enrollments.models import StudentEnrollment, PromotionAction
from app.modules.enrollments.router import PromotionRequest, PromotionEntry, promote, roster
from app.modules.admissions.router import enrollment_history, edit_student, student_read
from app.modules.admissions.schemas import StudentCreate
from app.modules.attendance.models import StudentAttendance, AttendanceStatus
from app.modules.attendance.router import save_attendance
from app.modules.attendance.schemas import AttendanceSave, AttendanceEntry
from app.modules.enrollments.tools import RearrangeRequest, MonitorRequest, rearrange_rolls, assign_monitor, get_monitor
from app.modules.enrollments.models import ClassMonitor

async def main():
    school_id, other_id = uuid.uuid4(), uuid.uuid4()
    user = SimpleNamespace(school_id=school_id)
    async with SessionLocal() as db:
        try:
            db.add_all([School(id=identifier, school_code=f'ROL-{uuid.uuid4().hex[:8]}', name='Rollover verification', bundle_code='BASIC', theme_config={}) for identifier in [school_id, other_id]])
            await db.flush()
            source = AcademicSession(school_id=school_id, name='Source', start_date=date.today(), end_date=date.today() + timedelta(days=90), is_active=True)
            target = AcademicSession(school_id=school_id, name='Next', start_date=date.today() + timedelta(days=100), end_date=date.today() + timedelta(days=450))
            foreign_session = AcademicSession(school_id=other_id, name='Other tenant', start_date=date.today() + timedelta(days=100), end_date=date.today() + timedelta(days=450))
            c5, c6 = SchoolClass(school_id=school_id, name='5'), SchoolClass(school_id=school_id, name='6')
            db.add_all([source, target, foreign_session, c5, c6])
            await db.flush()
            a, b = Section(school_id=school_id, class_id=c5.id, name='A'), Section(school_id=school_id, class_id=c6.id, name='B')
            db.add_all([a, b])
            await db.flush()
            people = []
            enrollments = []
            for index, name in enumerate(['Ada', 'Bea', 'Cyd', 'Dan', 'Existing target student']):
                person = Student(school_id=school_id, admission_no=f'VERIFY-{index}', full_name=name, gender='OTHER', dob=date(2015, 1, 1), guardian_name='Guardian', guardian_phone='1234567890')
                db.add(person)
                await db.flush()
                enrollment = StudentEnrollment(school_id=school_id, student_id=person.id, academic_session_id=source.id if index < 4 else target.id, class_id=c5.id if index < 4 else c6.id, section_id=a.id if index < 4 else b.id, roll_no=index + 1 if index < 4 else 2, status=StudentStatus.ACTIVE)
                db.add(enrollment)
                await db.flush()
                people.append(person.id)
                enrollments.append(enrollment.id)
            await db.commit()
            source_id, target_id, foreign_session_id, c5_id, c6_id, a_id, b_id = source.id, target.id, foreign_session.id, c5.id, c6.id, a.id, b.id
            async def snapshot():
                return (await db.execute(select(StudentEnrollment.id, StudentEnrollment.student_id, StudentEnrollment.academic_session_id, StudentEnrollment.class_id, StudentEnrollment.section_id, StudentEnrollment.roll_no, StudentEnrollment.status, StudentEnrollment.updated_at).where(StudentEnrollment.id.in_(enrollments[:4])).order_by(StudentEnrollment.id))).all()
            before = await snapshot()
            tools_group = dict(academic_session_id=source_id, class_id=c5_id, section_id=a_id)
            await assign_monitor(MonitorRequest(**tools_group, enrollment_id=enrollments[0]), db, user)
            monitor = await get_monitor(db, user, source_id, c5_id, a_id)
            assert monitor['enrollment_id'] == enrollments[0]
            await assign_monitor(MonitorRequest(**tools_group, enrollment_id=enrollments[1]), db, user)
            assert await db.scalar(select(func.count()).select_from(ClassMonitor).where(ClassMonitor.school_id == school_id)) == 1
            # Random mode is made deterministic here to force index-colliding roll swaps.
            with patch('app.modules.enrollments.tools.random.SystemRandom') as generator:
                generator.return_value.shuffle.side_effect = lambda items: items.reverse()
                await rearrange_rolls(RearrangeRequest(**tools_group, order='RANDOM'), db, user)
            swapped = dict((await db.execute(select(StudentEnrollment.student_id, StudentEnrollment.roll_no).where(StudentEnrollment.id.in_(enrollments[:4])))).all())
            assert swapped[people[0]] == 4 and swapped[people[3]] == 1
            await rearrange_rolls(RearrangeRequest(**tools_group), db, user)
            restored = dict((await db.execute(select(StudentEnrollment.student_id, StudentEnrollment.roll_no).where(StudentEnrollment.id.in_(enrollments[:4])))).all())
            assert restored == {student_id: index + 1 for index, student_id in enumerate(people[:4])}
            # Other session rolls were untouched by both operations.
            assert (await db.get(StudentEnrollment, enrollments[4])).roll_no == 2
            try:
                await assign_monitor(MonitorRequest(**tools_group, enrollment_id=enrollments[4]), db, user)
                raise AssertionError('Out-of-group monitor accepted')
            except HTTPException as exc:
                assert exc.status_code == 400
            await assign_monitor(MonitorRequest(**tools_group), db, user)
            assert (await get_monitor(db, user, source_id, c5_id, a_id))['enrollment_id'] is None
            before = await snapshot()
            base = dict(from_session_id=source_id, from_class_id=c5_id, from_section_id=a_id, to_session_id=target_id, to_class_id=c6_id, to_section_id=b_id)
            # Ada inserts successfully first; Bea conflicts with target roll 2. The entire batch must roll back.
            conflict = PromotionRequest(**base, roll_mode='KEEP_EXISTING', entries=[PromotionEntry(enrollment_id=identifier, action='PROMOTE') for identifier in enrollments[:2]])
            try:
                await promote(conflict, db, user)
                raise AssertionError('Conflicting retained rolls were accepted')
            except HTTPException as exc:
                assert exc.status_code == 409
            assert await db.scalar(select(func.count()).select_from(PromotionAction).where(PromotionAction.school_id == school_id)) == 0
            assert await db.scalar(select(func.count()).select_from(StudentEnrollment).where(StudentEnrollment.school_id == school_id)) == 5
            assert await snapshot() == before
            wrong_tenant = conflict.model_copy(update={'to_session_id': foreign_session_id})
            try:
                await promote(wrong_tenant, db, user)
                raise AssertionError('Cross-tenant destination was accepted')
            except HTTPException as exc:
                assert exc.status_code == 404
            payload = PromotionRequest(**base, entries=[PromotionEntry(enrollment_id=identifier, action=action) for identifier, action in zip(enrollments[:4], ['PROMOTE', 'DETAIN', 'PASS_OUT', 'SKIP'])])
            result = await promote(payload, db, user)
            assert result['processed'] == 3 and result['skipped'] == 1
            assert await snapshot() == before
            try:
                await rearrange_rolls(RearrangeRequest(**tools_group), db, user)
                raise AssertionError('Processed historical rolls changed')
            except HTTPException as exc:
                assert exc.status_code == 409
            destinations = (await db.scalars(select(StudentEnrollment).where(StudentEnrollment.school_id == school_id, StudentEnrollment.academic_session_id == target_id, StudentEnrollment.student_id.in_(people[:4])))).all()
            by_student = {e.student_id: e for e in destinations}
            assert by_student[people[0]].class_id == c6_id and by_student[people[0]].roll_no == 3
            assert by_student[people[1]].class_id == c5_id and by_student[people[1]].section_id == a_id and by_student[people[1]].roll_no == 1
            assert people[2] not in by_student and people[3] not in by_student
            history = await enrollment_history(people[0], db, user)
            assert len(history) == 2 and history[0].academic_session_id == target_id
            try:
                await promote(payload, db, user)
                raise AssertionError('Repeated promotion accepted')
            except HTTPException as exc:
                assert exc.status_code == 409
            attendance = AttendanceSave(academic_session_id=source_id, class_id=c5_id, section_id=a_id, attendance_date=date.today(), entries=[AttendanceEntry(student_id=people[0], status=AttendanceStatus.PRESENT)])
            await save_attendance(attendance, db, user)
            assert await db.scalar(select(StudentAttendance.student_id).where(StudentAttendance.school_id == school_id)) == people[0]
            rows = await roster(db, user, source_id, c5_id, a_id)
            assert len(rows) == 4 and sum(r.processed_action is not None for r in rows) == 3
            assert (await enrollment_history(people[2], db, user))[0].promotion_action == 'PASS_OUT'
            # Keep-existing mode succeeds when destination rolls are free; skipped students remain available.
            retained = PromotionRequest(**base, roll_mode='KEEP_EXISTING', entries=[PromotionEntry(enrollment_id=enrollments[3], action='DETAIN')])
            await promote(retained, db, user)
            dan_target = await db.scalar(select(StudentEnrollment).where(StudentEnrollment.student_id == people[3], StudentEnrollment.academic_session_id == target_id))
            assert dan_target.roll_no == 4 and dan_target.class_id == c5_id
            # A rolled source enrollment cannot be edited into a new placement.
            original = await db.get(StudentEnrollment, enrollments[0])
            person = await db.get(Student, people[0])
            edit = StudentCreate(**student_read(person, original).model_dump(exclude={'id', 'admission_id', 'promotion_action'}))
            try:
                await edit_student(people[0], edit.model_copy(update={'class_id': c6_id, 'section_id': b_id, 'roll_no': 99}), db, user)
                raise AssertionError('Historical source placement was editable')
            except HTTPException as exc:
                assert exc.status_code == 409
            # Alphabetical generation is deterministic regardless of request order.
            extra = []
            for offset, name in enumerate(['Zed', 'Eve'], 5):
                person = Student(school_id=school_id, admission_no=f'EXTRA-{offset}', full_name=name, gender='OTHER', dob=date(2015, 1, 1), guardian_name='Guardian', guardian_phone='1234567890')
                db.add(person)
                await db.flush()
                enrollment = StudentEnrollment(school_id=school_id, student_id=person.id, academic_session_id=source_id, class_id=c5_id, section_id=a_id, roll_no=offset, status=StudentStatus.ACTIVE)
                db.add(enrollment)
                await db.flush()
                extra.append((name, person.id, enrollment.id))
            await db.commit()
            alphabetical = PromotionRequest(**base, entries=[PromotionEntry(enrollment_id=eid, action='PROMOTE') for _, _, eid in extra])
            await promote(alphabetical, db, user)
            rolls = dict((await db.execute(select(Student.full_name, StudentEnrollment.roll_no).join(StudentEnrollment, StudentEnrollment.student_id == Student.id).where(Student.school_id == school_id, StudentEnrollment.academic_session_id == target_id, Student.id.in_([sid for _, sid, _ in extra])))).all())
            assert rolls == {'Eve': 4, 'Zed': 5}
            assert await snapshot() == before
            async with engine.connect() as connection:
                columns = await connection.run_sync(lambda sync: {c['name'] for c in inspect(sync).get_columns('students')})
            assert not columns.intersection({'academic_session_id', 'class_id', 'section_id', 'roll_no', 'status'})
            print('PASS: mixed actions, atomic rollback, tenant isolation, locked history, alphabetical/random rearrangement, monitor assign/replace/clear, rollover rolls, repeat protection, historical attendance')
        finally:
            await db.rollback()
            await db.execute(delete(School).where(School.id.in_([school_id, other_id])))
            await db.commit()
    await engine.dispose()

if __name__ == '__main__':
    asyncio.run(main())
