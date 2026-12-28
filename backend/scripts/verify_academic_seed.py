"""Verify annual seed persistence in an isolated tenant; always roll it back."""
import asyncio
import uuid
from types import SimpleNamespace

from sqlalchemy import func, select

from app import models  # noqa: F401
from app.core.db import SessionLocal, engine
from app.modules.admissions.models import StudentResult
from app.modules.admissions.records import get_student_profile
from app.modules.auth.models import Role
from app.modules.enrollments.models import StudentEnrollment
from app.modules.fees.models import FeePayment
from app.modules.fees.service import collect
from app.modules.root.models import Bundle, School
from app.modules.timetable.models import TimetablePlan, TimetableSlot
from app.modules.users.router import teacher_details
from app.seed_academic_demo import build_academic_plan, fee_fixture, student_records_fixture, recoverable_seed_marker
from app.seed_demo import persist_plan


async def main():
    code = f'SEED-VERIFY-{uuid.uuid4().hex[:8]}'
    plan = build_academic_plan(school_code=code)
    results, plans, slots = student_records_fixture(plan)
    components, requests = fee_fixture(plan)
    try:
        async with SessionLocal() as db:
            transaction = await db.begin()
            try:
                role, bundle = await db.get(Role, 'GLOBAL_ADMIN'), await db.get(Bundle, 'BASIC')
                assert role and bundle, 'Run the base role/bundle seed first'
                admin = await persist_plan(db, plan, bundle, role, uuid.uuid4().hex, admin_email=f'{code.lower()}@rdhs.com')
                db.add_all([*results, *plans, *slots, *components])
                await db.flush()
                user = SimpleNamespace(id=admin.id, school_id=plan.school.id)
                for request in requests:
                    await collect(db, user, request, commit=False)
                for model, expected in [(StudentEnrollment, 72), (StudentResult, len(results)), (TimetablePlan, 6), (TimetableSlot, 108), (FeePayment, 48)]:
                    actual = await db.scalar(select(func.count()).select_from(model).where(model.school_id == plan.school.id))
                    assert actual == expected, model.__tablename__
                profile = await get_student_profile(plan.students[0].id, db, user)
                assert profile['profile_complete'] is True and len(profile['siblings']) == 3
                assert len(profile['enrollments']) == 2 and all(record['remarks'] for record in profile['enrollments'])
                assert len(profile['profile']['previous_schools']) == 2
                teacher = await teacher_details(plan.teachers[-1].id, db, user)
                assert len(teacher['profile']['experience']) == 2 and teacher['eligible_class_ids']
                assert teacher['schedule']
                plan.school.theme_config = {'preset': 'sunset_amber'}
                await db.flush()
                marker = await recoverable_seed_marker(db, plan.school)
                assert marker and marker['kind'] == 'academic' and marker['year'] == 2026
                assert plan.school.theme_config == {'preset': 'sunset_amber'}
            finally:
                await transaction.rollback()
        async with SessionLocal() as db:
            assert await db.scalar(select(School.id).where(School.school_code == code)) is None
        print('PASS: annual seed profiles, siblings, session results/remarks, timetables and fee receipts persisted correctly inside a rolled-back transaction. No seed data was retained.')
    finally:
        await engine.dispose()


if __name__ == '__main__':
    asyncio.run(main())
