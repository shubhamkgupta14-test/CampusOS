"""Verify printable snapshots and school-wide editable timetables in isolated schools."""
import asyncio
import uuid
from datetime import date
from itertools import combinations
from sqlalchemy import delete, insert
import httpx
from app import models  # noqa: F401
from app.core.config import get_settings
from app.core.db import SessionLocal, engine
from app.core.security import create_access_token, hash_password
from app.main import app
from app.modules.root.models import School, SchoolModule
from app.modules.auth.models import User, Role
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject
from app.modules.users.models import Teacher, teacher_subjects
from app.modules.admissions.models import Student, StudentResult
from app.modules.enrollments.models import StudentEnrollment
from app.modules.timetable.service import conflicts


async def main():
    identifiers = [uuid.uuid4(), uuid.uuid4()]
    settings = get_settings()
    year = date.today().year
    try:
        async with SessionLocal() as db:
            schools = [School(id=identifier, school_code=f'DOC-{uuid.uuid4().hex[:8]}', name='Document verification school', bundle_code='BASIC', theme_config={}) for identifier in identifiers]
            db.add_all(schools)
            await db.flush()
            role = await db.get(Role, 'GLOBAL_ADMIN')
            users = [User(school_id=identifier, email=f'verify-{identifier.hex}@example.com', full_name='Verification Admin', password_hash=hash_password(uuid.uuid4().hex), roles=[role]) for identifier in identifiers]
            db.add_all(users)
            db.add_all([SchoolModule(school_id=identifier, module_code='CERTIFICATES') for identifier in identifiers])
            session = AcademicSession(school_id=identifiers[0], name='Current session', start_date=date(year, 1, 1), end_date=date(year, 12, 31), is_active=True)
            grades = [SchoolClass(school_id=identifiers[0], name=str(value)) for value in [5, 6]]
            subjects = [Subject(school_id=identifiers[0], name=value, code=value.upper()) for value in ['Math', 'Science']]
            teachers = [Teacher(school_id=identifiers[0], employee_code=f'T-{index}', full_name=f'Qualified Teacher {index}') for index in range(3)]
            student = Student(school_id=identifiers[0], admission_no='DOC-STUDENT', full_name='Document Student', guardian_name='Guardian', guardian_phone='9999999999', profile_data={'aadhaar': '000001000001'})
            db.add_all([session, *grades, *subjects, *teachers, student])
            await db.flush()
            sections = [Section(school_id=identifiers[0], class_id=grades[0].id, name=value) for value in ['A', 'B']]
            db.add_all(sections)
            await db.flush()
            enrollment = StudentEnrollment(school_id=identifiers[0], student_id=student.id, academic_session_id=session.id, class_id=grades[0].id, section_id=sections[0].id, roll_no=1, remarks='Good progress')
            db.add(enrollment)
            await db.flush()
            scores = [StudentResult(school_id=identifiers[0], enrollment_id=enrollment.id, subject_id=subject.id, assessment_name='Half-yearly', marks_obtained=80 + index * 10, maximum_marks=100, remarks='Recorded result') for index, subject in enumerate(subjects)]
            db.add_all(scores)
            await db.execute(insert(teacher_subjects), [dict(teacher_id=teacher.id, subject_id=subject.id) for teacher in teachers for subject in subjects])
            await db.commit()
            student_id, enrollment_id, session_id = str(student.id), str(enrollment.id), str(session.id)
            subject_ids = [str(item.id) for item in subjects]
            scopes = [dict(class_id=str(grades[0].id), section_id=str(section.id)) for section in sections] + [dict(class_id=str(grades[1].id), section_id=None)]
            tokens = [create_access_token(user_id=str(user.id), role='GLOBAL_ADMIN', school_id=str(user.school_id)) for user in users]
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=f'http://{settings.backend_host}:{settings.backend_port}', headers={'Authorization': f'Bearer {tokens[0]}'}) as client:
            foreign = {'Authorization': f'Bearer {tokens[1]}'}
            document_path = f'/api/v1/school/students/{student_id}/documents'
            issued = []
            for kind in ['ID_CARD', 'REPORT_CARD', 'BONAFIDE']:
                payload = dict(request_id=str(uuid.uuid4()), enrollment_id=enrollment_id, kind=kind, assessment_name='Half-yearly' if kind == 'REPORT_CARD' else None, purpose='School records')
                response = await client.post(document_path, json=payload)
                assert response.status_code == 201, response.text
                document = response.json()
                assert 'aadhaar' not in response.text
                assert (await client.post(document_path, json=payload)).json()['id'] == document['id']
                assert (await client.post(document_path, json={**payload, 'purpose': 'Changed'})).status_code == 409
                issued.append(document)
            assert len({item['document_no'] for item in issued}) == 3
            assert issued[1]['percentage'] == '85.00' and len(issued[1]['results']) == 2
            async with SessionLocal() as db:
                saved = await db.get(StudentResult, scores[0].id)
                saved.marks_obtained = 100
                await db.commit()
            assert (await client.get(f'{document_path}/{issued[1]["id"]}')).json()['percentage'] == '85.00'
            assert len((await client.get(document_path)).json()) == 3
            assert (await client.get(f'{document_path}/{issued[0]["id"]}', headers=foreign)).status_code == 404
            assert (await client.post(document_path, json={**payload, 'request_id': str(uuid.uuid4())}, headers=foreign)).status_code == 404
            assert (await client.delete(f'/api/v1/school/students/{student_id}')).status_code == 409
            no_scores = await client.post(document_path, json=dict(request_id=str(uuid.uuid4()), enrollment_id=enrollment_id, kind='REPORT_CARD', assessment_name='Missing exam'))
            assert no_scores.status_code == 409
            schedule = dict(academic_session_id=session_id, weekdays=[0, 1], periods_per_day=3, start_time='09:00', period_duration=40,
                lunch_after_period=1, lunch_duration=30, schedule_mode='WEEKLY', requirements=[dict(**scope, subject_id=subject_id, teacher_id=None, periods_per_week=2) for scope in scopes for subject_id in subject_ids])
            assert (await client.post('/api/v1/school/timetable/generate-school', json={**schedule, 'requirements': schedule['requirements'][:2]})).status_code == 400
            generated = await client.post('/api/v1/school/timetable/generate-school', json=schedule)
            assert generated.status_code == 201, generated.text
            async def slots():
                return (await client.get(f'/api/v1/school/timetable?academic_session_id={session_id}')).json()
            all_slots = await slots()
            assert len(all_slots) == 12 and not any(conflicts(a, b) for a, b in combinations(all_slots, 2))
            assert all(item['end_minute'] <= 580 or item['start_minute'] >= 610 for item in all_slots)
            source = all_slots[0]
            target = next(scope for scope in scopes if (scope['class_id'], scope['section_id']) != (source['class_id'], source['section_id']))
            coordinate = dict(academic_session_id=session_id, **target, weekday=source['weekday'], period_number=source['period_number'])
            query = {key: value for key, value in {**coordinate, 'subject_id': source['subject_id']}.items() if value is not None}
            availability = (await client.get('/api/v1/school/timetable/available-teachers', params=query)).json()
            assert source['teacher_id'] in {teacher['id'] for teacher in availability['unavailable']}
            assert (await client.put('/api/v1/school/timetable/cell', json={**coordinate, 'subject_id': source['subject_id'], 'teacher_id': source['teacher_id']})).status_code == 409
            idle = availability['available'][0]['id']
            assert (await client.put('/api/v1/school/timetable/cell', json={**coordinate, 'subject_id': source['subject_id'], 'teacher_id': idle})).status_code == 200
            details = await client.get(f'/api/v1/school/setup/classes/{target["class_id"]}/details', params={'section_id': target['section_id']} if target['section_id'] else {})
            assert details.status_code == 200 and details.json()['timetable_assignments']
            repeated = await client.post('/api/v1/school/timetable/generate-school', json={**schedule, 'schedule_mode': 'DAILY', 'replace_existing': True})
            assert repeated.status_code == 201, repeated.text
            all_slots = await slots()
            for scope in scopes:
                patterns = [{(slot['period_number'], slot['subject_id'], slot['teacher_id']) for slot in all_slots if slot['class_id'] == scope['class_id'] and slot['section_id'] == scope['section_id'] and slot['weekday'] == day} for day in [0, 1]]
                assert patterns[0] == patterns[1]
            coordinate = dict(academic_session_id=session_id, **scopes[0], weekday=0, period_number=1)
            cleared = await client.put('/api/v1/school/timetable/cell', json=coordinate)
            assert cleared.status_code == 200 and cleared.json()['updated_days'] == [0, 1]
            assert (await client.put('/api/v1/school/timetable/cell', json=coordinate, headers=foreign)).status_code == 404
            second_coordinate = {**coordinate, **scopes[1]}
            assert (await client.put('/api/v1/school/timetable/cell', json=second_coordinate)).status_code == 200
            query = {key: value for key, value in {**coordinate, 'subject_id': subject_ids[0]}.items() if value is not None}
            idle = (await client.get('/api/v1/school/timetable/available-teachers', params=query)).json()['available'][0]['id']
            competing = await asyncio.gather(*[client.put('/api/v1/school/timetable/cell', json={**cell, 'subject_id': subject_ids[0], 'teacher_id': idle}) for cell in [coordinate, second_coordinate]])
            assert sorted(response.status_code for response in competing) == [200, 409]
            assert not any(conflicts(a, b) for a, b in combinations(await slots(), 2))
        print('PASS: printable immutable documents, idempotent generation, school-wide schedules, lunch breaks, daily patterns, qualified idle teachers, cell conflicts, class assignments and tenant isolation.')
    finally:
        async with SessionLocal() as db:
            await db.execute(delete(School).where(School.id.in_(identifiers)))
            await db.commit()
        await engine.dispose()


if __name__ == '__main__':
    asyncio.run(main())
