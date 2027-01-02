"""Check attendance reads/saves in an isolated transaction; retain no test data."""
import asyncio
import uuid
from datetime import date

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import models  # noqa: F401
from app.core.db import SessionLocal, engine, get_db
from app.core.deps import get_current_user
from app.main import app
from app.modules.admissions.models import Student
from app.modules.auth.schemas import AuthenticatedUser
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section
from app.modules.enrollments.models import StudentEnrollment
from app.modules.root.models import School


async def main():
    school_id, foreign_school_id, session_id, class_id, section_id = [uuid.uuid4() for _ in range(5)]
    original_overrides = dict(app.dependency_overrides)
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            try:
                async with AsyncSession(bind=connection, expire_on_commit=False, join_transaction_mode='create_savepoint') as db:
                    db.add_all([School(id=identifier, school_code=f'ATT-{identifier.hex[:12]}', name='Attendance verification', bundle_code='BASIC') for identifier in [school_id, foreign_school_id]])
                    await db.flush()
                    db.add(AcademicSession(id=session_id, school_id=school_id, name='2026-27', start_date=date(2026, 7, 1), end_date=date(2027, 6, 30), is_active=True))
                    db.add(SchoolClass(id=class_id, school_id=school_id, name='5'))
                    await db.flush()
                    db.add(Section(id=section_id, school_id=school_id, class_id=class_id, name='A'))
                    students = [Student(id=uuid.uuid4(), school_id=school_id, admission_no=f'TEST-{index}', full_name=f'Test Student {index}', guardian_name='Test Guardian', guardian_phone='9000000000') for index in range(5)]
                    db.add_all(students)
                    await db.flush()
                    db.add_all([StudentEnrollment(school_id=school_id, student_id=student.id, academic_session_id=session_id, class_id=class_id, section_id=section_id if index < 4 else None, roll_no=index + 1) for index, student in enumerate(students)])
                    await db.flush()
                    async def database():
                        yield db
                    current = AuthenticatedUser(uuid.uuid4(), school_id, 'GLOBAL_ADMIN', 'test@example.com', 'Verifier')
                    app.dependency_overrides[get_db] = database
                    app.dependency_overrides[get_current_user] = lambda: current
                    params = dict(academic_session_id=str(session_id), class_id=str(class_id), section_id=str(section_id), attendance_date='2026-12-28')
                    async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url='http://testserver') as client:
                        assert (await client.get('/api/v1/school/attendance', params=params)).status_code == 200
                        statuses = ['PRESENT', 'LATE', 'ABSENT', 'HALFDAY']
                        body = {**params, 'entries': [dict(student_id=str(student.id), status=statuses[index]) for index, student in enumerate(students[:4])]}
                        saved = await client.post('/api/v1/school/attendance', json=body)
                        assert saved.status_code == 200, saved.text
                        rows = (await client.get('/api/v1/school/attendance', params=params)).json()
                        assert {row['status'] for row in rows} == set(statuses)
                        assert (await client.get('/api/v1/school/attendance', params={**params, 'attendance_date': '2026-12-27'})).json() == []
                        assert (await client.get('/api/v1/school/attendance', params={**params, 'attendance_date': 'invalid'})).status_code == 422
                        body['entries'][0]['status'] = 'ABSENT'
                        assert (await client.post('/api/v1/school/attendance', json=body)).status_code == 422
                        body['reason'] = 'Corrected after checking classroom register'
                        assert (await client.post('/api/v1/school/attendance', json=body)).status_code == 200
                        assert len((await client.get('/api/v1/school/attendance', params=params)).json()) == 4
                        without_section = {key: value for key, value in params.items() if key != 'section_id'}
                        assert (await client.post('/api/v1/school/attendance', json={**without_section, 'entries': [dict(student_id=str(students[-1].id), status='LATE')]})).status_code == 200
                        assert len((await client.get('/api/v1/school/attendance', params=without_section)).json()) == 1
                        current = AuthenticatedUser(uuid.uuid4(), foreign_school_id, 'GLOBAL_ADMIN', 'other@example.com', 'Other verifier')
                        assert (await client.get('/api/v1/school/attendance', params=params)).json() == []
                        assert (await client.post('/api/v1/school/attendance', json=body)).status_code == 400
            finally:
                await transaction.rollback()
        async with SessionLocal() as db:
            assert await db.scalar(select(School.id).where(School.id.in_([school_id, foreign_school_id]))) is None
        print('PASS: attendance date reads, all four statuses, repeat saves, previous-day isolation, optional section, invalid dates and tenant isolation. No test records retained.')
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)
        await engine.dispose()


if __name__ == '__main__':
    asyncio.run(main())
