"""Database-backed API checks using synthetic tenants, removed on completion."""
import asyncio
import uuid
from datetime import date
from itertools import combinations

import httpx
from sqlalchemy import delete, insert

from app import models  # noqa: F401
from app.core.config import get_settings
from app.core.db import SessionLocal, engine
from app.core.security import create_access_token, hash_password
from app.main import app
from app.modules.admissions.models import Student
from app.modules.auth.models import Role, User
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject
from app.modules.enrollments.models import StudentEnrollment
from app.modules.root.models import School, SchoolModule
from app.modules.timetable.service import conflicts
from app.modules.users.models import Teacher, teacher_subjects


def family(student_number, father='900000000101', mother='900000000102'):
    return dict(aadhaar=f'900000000{student_number:03}', father_name='Synthetic Father', father_aadhaar=father,
        mother_name='Synthetic Mother', mother_aadhaar=mother, emergency_contact_name='Synthetic Emergency Contact', emergency_contact_phone='9999999999')


async def main():
    school_ids = [uuid.uuid4(), uuid.uuid4()]
    settings = get_settings()
    base_url = f'http://{settings.backend_host}:{settings.backend_port}'
    transport = httpx.ASGITransport(app=app)
    year = date.today().year
    try:
        async with SessionLocal() as db:
            role = await db.get(Role, 'GLOBAL_ADMIN')
            assert role, 'Seed the role/bundle catalog first'
            for number, identifier in enumerate(school_ids):
                db.add(School(id=identifier, school_code=f'REC-{uuid.uuid4().hex[:8]}', name='Synthetic verification school', bundle_code='BASIC', theme_config={}))
            await db.flush()
            users = [User(school_id=identifier, full_name='Synthetic Admin', email=f'admin-{identifier.hex}@example.com', password_hash=hash_password(uuid.uuid4().hex), roles=[role]) for identifier in school_ids]
            db.add_all(users)
            db.add(SchoolModule(school_id=school_ids[0], module_code='FEES_BASIC'))
            current = AcademicSession(school_id=school_ids[0], name='Current verification session', start_date=date(year, 1, 1), end_date=date(year, 12, 31), is_active=True)
            previous = AcademicSession(school_id=school_ids[0], name='Historical verification session', start_date=date(year - 1, 1, 1), end_date=date(year - 1, 12, 31))
            future = AcademicSession(school_id=school_ids[0], name='Upcoming verification session', start_date=date(year + 1, 1, 1), end_date=date(year + 1, 12, 31))
            grades = [SchoolClass(school_id=school_ids[0], name=str(grade)) for grade in [5, 6, 7]]
            subjects = [Subject(school_id=school_ids[0], name=name, code=name.upper()) for name in ['Mathematics', 'Science']]
            foreign_subject = Subject(school_id=school_ids[1], name='Foreign subject', code='FOREIGN')
            teachers = [Teacher(school_id=school_ids[0], full_name=f'Synthetic Teacher {i}', employee_code=f'VERIFY-T{i}') for i in range(2)]
            db.add_all([current, previous, future, *grades, *subjects, foreign_subject, *teachers])
            await db.flush()
            section = Section(school_id=school_ids[0], class_id=grades[0].id, name='A')
            db.add(section)
            await db.execute(insert(teacher_subjects), [dict(teacher_id=teacher.id, subject_id=subject.id) for teacher in teachers for subject in subjects])
            foreign_student = Student(school_id=school_ids[1], admission_no='FOREIGN-STUDENT', full_name='Foreign sibling must stay hidden', guardian_name='Synthetic Guardian', guardian_phone='9999999999', profile_data=family(3))
            db.add(foreign_student)
            await db.commit()
            tokens = [create_access_token(user_id=str(user.id), role='GLOBAL_ADMIN', school_id=str(user.school_id)) for user in users]
            current_id, previous_id, future_id = current.id, previous.id, future.id
            grade_ids, subject_ids, teacher_ids = [grade.id for grade in grades], [subject.id for subject in subjects], [teacher.id for teacher in teachers]
            foreign_subject_id = foreign_subject.id
        async with httpx.AsyncClient(transport=transport, base_url=base_url, headers={'Authorization': f'Bearer {tokens[0]}'}) as client:
            async def approved(name):
                response = await client.post('/api/v1/school/admissions', json=dict(student_name=name, target_class_id=str(grade_ids[0]), guardian_name='Synthetic Guardian', guardian_phone='9999999999'))
                assert response.status_code == 201, response.text
                identifier = response.json()['id']
                for stage in ['APPLIED', 'APPROVED']:
                    assert (await client.patch(f'/api/v1/school/admissions/{identifier}', json={'status': stage})).status_code == 200
                return identifier
            application = await approved('Synthetic Student One')
            placement = dict(full_name='Synthetic Student One', guardian_name='Synthetic Guardian', guardian_phone='9999999999', academic_session_id=str(current_id), class_id=str(grade_ids[0]), section_id=None, roll_no=1)
            path = f'/api/v1/school/admissions/{application}/enroll'
            assert (await client.post(path, json=placement)).status_code == 422
            enrolled = await client.post(path, json={**placement, 'profile': family(1)})
            assert enrolled.status_code == 200, enrolled.text
            student_id = enrolled.json()['student_id']
            assert (await client.post(path, json={**placement, 'profile': family(1)})).status_code == 409
            second_application = await approved('Synthetic Student Two')
            duplicate = await client.post(f'/api/v1/school/admissions/{second_application}/enroll', json={**placement, 'roll_no': 2, 'profile': family(1)})
            assert duplicate.status_code == 409
            second = await client.post(f'/api/v1/school/admissions/{second_application}/enroll', json={**placement, 'full_name': 'Synthetic Student Two', 'roll_no': 2, 'profile': family(2, father='900000000102', mother='900000000103')})
            assert second.status_code == 200, second.text
            profile = (await client.get(f'/api/v1/school/students/{student_id}')).json()
            assert profile['dob'] is None and profile['gender'] is None
            assert len(profile['siblings']) == 1 and profile['siblings'][0]['id'] == second.json()['student_id']
            assert profile['profile_complete'] is True
            listing = (await client.get('/api/v1/school/students')).json()
            assert all('profile' not in row and 'profile_data' not in row and 'aadhaar' not in row for row in listing)
            enrollment_id = profile['enrollments'][0]['id']
            async with SessionLocal() as db:
                old = StudentEnrollment(school_id=school_ids[0], student_id=uuid.UUID(student_id), academic_session_id=previous_id, class_id=grade_ids[1], roll_no=1, remarks='Historical record')
                db.add(old)
                await db.commit()
                old_enrollment_id = old.id
            result = dict(enrollment_id=enrollment_id, subject_id=str(subject_ids[0]), assessment_name='Annual assessment', marks_obtained='85', maximum_marks='100', remarks='Good progress')
            assert (await client.post(f'/api/v1/school/students/{student_id}/results', json={**result, 'marks_obtained': '101'})).status_code == 422
            assert (await client.post(f'/api/v1/school/students/{student_id}/results', json={**result, 'subject_id': str(foreign_subject_id)})).status_code == 404
            saved = await client.post(f'/api/v1/school/students/{student_id}/results', json=result)
            assert saved.status_code == 201, saved.text
            assert (await client.post(f'/api/v1/school/students/{student_id}/results', json=result)).status_code == 409
            assert (await client.post(f'/api/v1/school/students/{student_id}/results', json={**result, 'enrollment_id': str(old_enrollment_id), 'marks_obtained': '75'})).status_code == 201
            assert (await client.patch(f'/api/v1/school/students/{student_id}/enrollments/{enrollment_id}/remarks', json={'remarks': 'Current session remark'})).status_code == 204
            profile = (await client.get(f'/api/v1/school/students/{student_id}')).json()
            assert profile['enrollments'][0]['percentage'] == '85.00'
            assert profile['enrollments'][1]['remarks'] == 'Historical record' and profile['enrollments'][1]['class_id'] == str(grade_ids[1])
            result_id = profile['enrollments'][0]['results'][0]['id']
            assert (await client.put(f'/api/v1/school/students/{student_id}/results/{result_id}', json={**result, 'marks_obtained': '90'})).status_code == 200
            assert (await client.get(f'/api/v1/school/students/{student_id}')).json()['enrollments'][0]['percentage'] == '90.00'
            update = {key: profile[key] for key in ['full_name', 'gender', 'dob', 'guardian_name', 'guardian_phone', 'profile']}
            update['profile'] = {**update['profile'], 'address': 'Synthetic test address', 'blood_group': 'O+'}
            assert (await client.patch(f'/api/v1/school/students/{student_id}/profile', json=update)).status_code == 200
            invalid = {**update, 'profile': {**update['profile'], 'father_aadhaar': None}}
            assert (await client.patch(f'/api/v1/school/students/{student_id}/profile', json=invalid)).status_code == 422
            history = await client.get(f'/api/v1/school/fees/students/{student_id}')
            assert history.status_code == 200 and len(history.json()['history']) == 2

            def load(grade, subject, teacher, count):
                return dict(class_id=str(grade_ids[grade]), section_id=None, subject_id=str(subject_ids[subject]), teacher_id=str(teacher_ids[teacher]), periods_per_week=count)
            schedule = dict(academic_session_id=str(current_id), weekdays=[0, 1, 2], periods_per_day=2, start_time='09:00', period_duration=40, requirements=[load(0, 0, 0, 3), load(0, 1, 1, 2)])
            assert (await client.post('/api/v1/school/timetable/generate', json={**schedule, 'academic_session_id': str(future_id)})).status_code == 409
            created = await client.post('/api/v1/school/timetable/generate', json=schedule)
            assert created.status_code == 201, created.text
            second_schedule = {**schedule, 'requirements': [load(1, 0, 0, 3), load(1, 1, 1, 2)]}
            assert (await client.post('/api/v1/school/timetable/generate', json=second_schedule)).status_code == 201
            async def slots():
                response = await client.get(f'/api/v1/school/timetable?academic_session_id={current_id}')
                assert response.status_code == 200, response.text
                return response.json()
            before = await slots()
            assert len(before) == 10 and not any(conflicts(a, b) for a, b in combinations(before, 2))
            plans = (await client.get(f'/api/v1/school/timetable/plans?academic_session_id={current_id}')).json()
            assert len(plans) == 2 and all(plan['periods_per_day'] == 2 for plan in plans)
            impossible = {**schedule, 'replace_existing': True, 'requirements': [load(0, 0, 0, 6)]}
            assert (await client.post('/api/v1/school/timetable/generate', json=impossible)).status_code == 409
            assert {slot['id'] for slot in await slots()} == {slot['id'] for slot in before}
            assert (await client.get(f'/api/v1/school/timetable/plans?academic_session_id={current_id}')).json() == plans
            assert (await client.post('/api/v1/school/timetable/generate', json=schedule)).status_code == 409
            replacement = await client.post('/api/v1/school/timetable/generate', json={**schedule, 'replace_existing': True, 'requirements': [load(0, 0, 0, 3)]})
            assert replacement.status_code == 201, replacement.text
            after = await slots()
            assert len(after) == 8 and not any(conflicts(a, b) for a, b in combinations(after, 2))
            other_ids = {slot['id'] for slot in before if slot['class_id'] == str(grade_ids[1])}
            assert other_ids <= {slot['id'] for slot in after}
            assert (await client.delete(f'/api/v1/school/teachers/{teacher_ids[0]}')).status_code == 409
            # Both requests need four of one teacher's six slots. School row locking
            # must serialize them so only one succeeds and no overlap is committed.
            concurrent = await asyncio.gather(
                client.post('/api/v1/school/timetable/generate', json={**schedule, 'replace_existing': True, 'requirements': [load(1, 1, 1, 4)]}),
                client.post('/api/v1/school/timetable/generate', json={**schedule, 'requirements': [load(2, 1, 1, 4)]}),
            )
            assert sorted(response.status_code for response in concurrent) == [201, 409]
            concurrent_slots = await slots()
            assert not any(conflicts(a, b) for a, b in combinations(concurrent_slots, 2))
            foreign_headers = {'Authorization': f'Bearer {tokens[1]}'}
            assert (await client.get(f'/api/v1/school/students/{student_id}', headers=foreign_headers)).status_code == 404
            assert (await client.post(f'/api/v1/school/students/{student_id}/results', json=result, headers=foreign_headers)).status_code == 404
            assert (await client.get(f'/api/v1/school/timetable?academic_session_id={current_id}', headers=foreign_headers)).status_code == 404
            assert (await client.delete(f'/api/v1/school/timetable/{after[0]["id"]}', headers=foreign_headers)).status_code == 404
            assert (await client.delete(f'/api/v1/school/students/{student_id}/results/{result_id}', headers=foreign_headers)).status_code == 404
            assert (await client.delete(f'/api/v1/school/students/{student_id}/results/{result_id}')).status_code == 204
        print('Verified: final enrollment validation, private profiles, same-school siblings, session results/remarks, fee history, teacher/class conflicts, atomic timetable replacement and tenant isolation.')
    finally:
        async with SessionLocal() as db:
            await db.execute(delete(School).where(School.id.in_(school_ids)))
            await db.commit()
        await engine.dispose()


if __name__ == '__main__':
    asyncio.run(main())
