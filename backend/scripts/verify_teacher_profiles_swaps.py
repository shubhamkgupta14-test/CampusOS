"""Verify teacher profiles, eligibility, documents and atomic swaps in isolated tenants."""
import asyncio
import uuid
from datetime import date
from itertools import combinations
import httpx
from sqlalchemy import delete
from app import models  # noqa: F401
from app.core.config import get_settings
from app.core.db import SessionLocal, engine
from app.core.security import create_access_token, hash_password
from app.main import app
from app.modules.root.models import School, SchoolModule
from app.modules.auth.models import User, Role
from app.modules.core_setup.models import AcademicSession, SchoolClass, Subject, Section
from app.modules.admissions.models import Student
from app.modules.enrollments.models import StudentEnrollment
from app.modules.timetable.service import conflicts


async def main():
    schools = [uuid.uuid4(), uuid.uuid4()]
    settings = get_settings()
    year = date.today().year
    try:
        async with SessionLocal() as db:
            db.add_all([School(id=identifier, school_code=f'TCH-{uuid.uuid4().hex[:8]}', name='Teacher verification school', bundle_code='BASIC', theme_config={}) for identifier in schools])
            await db.flush()
            role = await db.get(Role, 'GLOBAL_ADMIN')
            users = [User(school_id=identifier, email=f'teacher-verify-{identifier.hex}@example.com', full_name='Verification Admin', password_hash=hash_password(uuid.uuid4().hex), roles=[role]) for identifier in schools]
            db.add_all(users)
            db.add_all([SchoolModule(school_id=identifier, module_code='CERTIFICATES') for identifier in schools])
            session = AcademicSession(school_id=schools[0], name='Current session', start_date=date(year, 1, 1), end_date=date(year, 12, 31), is_active=True)
            classes = [SchoolClass(school_id=schools[0], name=str(number)) for number in [5, 6]]
            subjects = [Subject(school_id=schools[0], code=name.upper(), name=name) for name in ['Math', 'Science']]
            student = Student(school_id=schools[0], admission_no='HISTORY-TEST', full_name='School History Student', guardian_name='Guardian', guardian_phone='9999999999')
            db.add_all([session, *classes, *subjects, student])
            await db.flush()
            sections = [Section(school_id=schools[0],class_id=school_class.id,name='A') for school_class in classes]
            db.add_all(sections)
            await db.flush()
            section_ids = [str(section.id) for section in sections]
            db.add(StudentEnrollment(school_id=schools[0], student_id=student.id, academic_session_id=session.id, class_id=classes[0].id, roll_no=1))
            await db.commit()
            session_id, class_ids, subject_ids = str(session.id), [str(item.id) for item in classes], [str(item.id) for item in subjects]
            student_id = str(student.id)
            tokens = [create_access_token(user_id=str(user.id), role='GLOBAL_ADMIN', school_id=str(user.school_id)) for user in users]
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=f'http://{settings.backend_host}:{settings.backend_port}', headers={'Authorization': f'Bearer {tokens[0]}'}) as client:
            foreign = {'Authorization': f'Bearer {tokens[1]}'}
            profile = dict(joining_date=f'{year - 1}-07-01', designation='Subject teacher', qualifications='B.Ed.', experience=[dict(school_name='Previous School One', designation='Assistant teacher', start_year=2015, end_year=2018), dict(school_name='Previous School Two', designation='Teacher', start_year=2018, end_year=2024)])
            bodies, teacher_ids = [], []
            for index in range(2):
                body = dict(full_name=f'Profile Teacher {index}', subject_ids=subject_ids, eligible_class_ids=[class_ids[index]], eligible_class_sections=[dict(class_id=class_ids[index],section_id=section_ids[index])], assigned_class_id=class_ids[index],assigned_section_id=section_ids[index], profile=profile)
                response = await client.post('/api/v1/school/teachers', json=body)
                assert response.status_code == 201, response.text
                assert f'-T-{str(year - 1)[-2:]}-' in response.json()['employee_code']
                body['employee_code'] = response.json()['employee_code']
                bodies.append(body)
                teacher_ids.append(response.json()['id'])
            details = (await client.get(f'/api/v1/school/teachers/{teacher_ids[0]}')).json()
            assert len(details['profile']['experience']) == 2 and details['eligible_class_ids'] == [class_ids[0]]
            assert (await client.get(f'/api/v1/school/teachers/{teacher_ids[0]}', headers=foreign)).status_code == 404
            invalid = await client.put(f'/api/v1/school/teachers/{teacher_ids[0]}', json={**bodies[0], 'eligible_class_sections': [dict(class_id=str(uuid.uuid4()),section_id=None)]})
            assert invalid.status_code == 400
            for class_id in class_ids:
                assigned = await client.put(f'/api/v1/school/setup/classes/{class_id}/subjects',json=dict(academic_session_id=session_id,subject_ids=subject_ids))
                assert assigned.status_code==200,assigned.text
            schedule = dict(academic_session_id=session_id, weekdays=[0, 1], periods_per_day=2, start_time='09:00', period_duration=40, schedule_mode='DAILY', requirements=[dict(class_id=class_ids[index], section_id=section_ids[index], teacher_id=teacher_ids[index], subject_id=subject_id, periods_per_week=2) for index in range(2) for subject_id in subject_ids])
            generated = await client.post('/api/v1/school/timetable/generate-school', json=schedule)
            assert generated.status_code == 201, generated.text
            async def slots():
                return (await client.get(f'/api/v1/school/timetable?academic_session_id={session_id}')).json()
            before = await slots()
            source = next(item for item in before if item['class_id'] == class_ids[0] and item['weekday'] == 0 and item['period_number']==2)
            target = next(item for item in before if item['class_id'] == class_ids[1] and item['weekday'] == 0 and item['period_number']==2)
            assert source['start_minute'] == target['start_minute']
            coordinate = dict(academic_session_id=session_id, class_id=class_ids[0], section_id=section_ids[0], weekday=0, period_number=source['period_number'])
            async def options():
                return (await client.get('/api/v1/school/timetable/available-teachers', params={key: value for key, value in {**coordinate, 'subject_id': source['subject_id']}.items() if value is not None})).json()
            table = await options()
            assert table['teachers'][0]['status'] == 'CURRENT'
            assert teacher_ids[1] not in {item['id'] for item in table['teachers']}
            assert (await client.put('/api/v1/school/timetable/cell', json={**coordinate, 'subject_id': source['subject_id'], 'teacher_id': teacher_ids[1]})).status_code == 400
            swap = dict(**coordinate, subject_id=source['subject_id'], teacher_id=teacher_ids[1], expected_teacher_id=teacher_ids[0], source_slot_id=source['id'], target_slot_id=target['id'])
            assert (await client.put('/api/v1/school/timetable/cell/swap', json=swap)).status_code == 409
            assert {item['id']: item['teacher_id'] for item in await slots()} == {item['id']: item['teacher_id'] for item in before}
            for index in range(2):
                bodies[index]['eligible_class_ids'] = class_ids
                bodies[index]['eligible_class_sections'] = [dict(class_id=class_id,section_id=section_id) for class_id,section_id in zip(class_ids,section_ids)]
                assert (await client.put(f'/api/v1/school/teachers/{teacher_ids[index]}', json=bodies[index])).status_code == 200
            assert next(item for item in (await options())['teachers'] if item['id'] == teacher_ids[1])['can_swap']
            pair = await asyncio.gather(*[client.put('/api/v1/school/timetable/cell/swap', json=swap) for _ in range(2)])
            assert sorted(response.status_code for response in pair) == [200, 409]
            after = await slots()
            assert len(after) == 8 and not any(conflicts(a, b) for a, b in combinations(after, 2))
            assert all(item['teacher_id'] == teacher_ids[1] for item in after if item['class_id'] == class_ids[0] and item['period_number']==2)
            assert all(item['teacher_id'] == teacher_ids[0] for item in after if item['class_id'] == class_ids[1] and item['period_number']==2)
            assert all(item['teacher_id']==teacher_ids[class_ids.index(item['class_id'])] for item in after if item['period_number']==1)
            detail = (await client.get(f'/api/v1/school/teachers/{teacher_ids[0]}')).json()
            assert len(detail['schedule']) == 4 and {item['class_name'] for item in detail['schedule']} == {'5','6'}
            assert (await client.put(f'/api/v1/school/teachers/{teacher_ids[0]}', json={**bodies[0], 'eligible_class_sections': [dict(class_id=class_ids[0],section_id=section_ids[0])]})).status_code == 409
            assert (await client.put('/api/v1/school/timetable/cell/swap', json=swap, headers=foreign)).status_code == 404
            doc_path = f'/api/v1/school/teachers/{teacher_ids[0]}/documents'
            issued = []
            for kind in ['ID_CARD', 'EMPLOYMENT_CERTIFICATE']:
                payload = dict(kind=kind, request_id=str(uuid.uuid4()))
                document = await client.post(doc_path, json=payload)
                assert document.status_code == 201, document.text
                issued.append(document.json())
                assert (await client.post(doc_path, json=payload)).json()['id'] == document.json()['id']
            assert len((await client.get(doc_path)).json()) == 2
            assert (await client.get(f'{doc_path}/{issued[0]["id"]}', headers=foreign)).status_code == 404
            assert (await client.delete(f'/api/v1/school/teachers/{teacher_ids[0]}')).status_code == 409
            body = dict(full_name='School History Student', guardian_name='Guardian', guardian_phone='9999999999', profile=dict(previous_schools=[dict(school_name='Preparatory School', start_year=2019, end_year=2021), dict(school_name='Primary School', start_year=2021, end_year=2025, class_name='4')]))
            updated = await client.patch(f'/api/v1/school/students/{student_id}/profile', json=body)
            assert updated.status_code == 200 and len(updated.json()['profile']['previous_schools']) == 2
        print('PASS: teacher profiles/experience, teaching-class eligibility, protected scheduled qualifications, day-wise schedules, teacher documents, multiple student schools, safe repeating swaps, concurrent/stale swap rejection and tenant isolation.')
    finally:
        async with SessionLocal() as db:
            await db.execute(delete(School).where(School.id.in_(schools)))
            await db.commit()
        await engine.dispose()


if __name__ == '__main__':
    asyncio.run(main())
