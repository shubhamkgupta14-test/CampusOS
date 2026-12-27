"""Realistic academic-year fixtures; optionally replace only marked demo tenants."""
import argparse
import asyncio
import secrets
import uuid
from collections import defaultdict
from datetime import date, timedelta
from types import SimpleNamespace
from decimal import Decimal
from sqlalchemy import select, delete, text, func
from app.seed_demo import DemoPlan, build_plan, persist_plan
from app.modules.auth.models import Role, User
from app.modules.users.models import Teacher
from app.modules.root.models import School, Bundle
from app.modules.core_setup.models import AcademicSession
from app.modules.admissions.models import StudentStatus
from app.modules.enrollments.models import StudentEnrollment, PromotionAction
from app.modules.attendance.models import StudentAttendance, AttendanceStatus
from app.modules.fees.models import FeeComponent, FeePayment
from app.modules.fees.schemas import CollectionInput
from app.modules.fees.service import collect
from app.core.human_id import make_human_id

DEFAULT_CODE = 'RDHS'
SCHOOL_NAME = 'R D H S School'
EMAIL_DOMAIN = 'rdhs.com'
ADMIN_EMAIL = f'demo.admin@{EMAIL_DOMAIN}'

def build_academic_plan(year=2026, school_code=DEFAULT_CODE, today=None):
    today = today or date.today()
    base = build_plan(year, school_code, students_per_section=6, today=date(year, 1, 1))
    namespace = uuid.uuid5(uuid.NAMESPACE_URL, f'campusos/academic-demo/v1/{base.school.school_code}/{year}')
    def identifier(value):
        return uuid.uuid5(namespace, value)
    school = base.school
    school.name = SCHOOL_NAME
    school.theme_config['demo_seed'] = {'version': 2, 'kind': 'academic', 'year': year}
    sessions = [AcademicSession(id=identifier(f'session/{start_year}'), school_id=school.id, name=f'{start_year}-{str(start_year + 1)[-2:]}', start_date=date(start_year, 7, 1), end_date=date(start_year + 1, 6, 30), is_active=start_year == year) for start_year in [year - 1, year]]
    classes = base.classes[:3]
    sections = [s for s in base.sections if s.class_id in {c.id for c in classes}]
    section_by_group = {(s.class_id, s.name): s.id for s in sections}
    original_sections = {s.id: s.name for s in base.sections}
    source_placements = {e.student_id: (e.class_id, e.section_id) for e in base.enrollments if e.academic_session_id == base.sessions[0].id}
    students = base.students[:48]
    selected_students = {s.id for s in students}
    links = [(a, sid) for a, sid in base.admission_links if sid in selected_students]
    applications = {sid: app for app, sid in links}
    enrollment_groups = defaultdict(list)
    for index, student in enumerate(students):
        original_class, original_section = source_placements[student.id]
        section_name = original_sections[original_section]
        if index < 36:
            source_index = next(i for i, c in enumerate(classes) if c.id == original_class)
            student.admission_no = make_human_id(school.school_code, 'S', year - 1, index + 1)
            student.dob = student.dob.replace(year=year - int(classes[source_index].name) - 6)
            enrollment_groups[(sessions[0].id, original_class, original_section)].append(student)
            if source_index < 2:
                target_class = classes[source_index + 1]
                enrollment_groups[(sessions[1].id, target_class.id, section_by_group[(target_class.id, section_name)])].append(student)
            applications[student.id].target_class_id = original_class
        else:
            student.admission_no = make_human_id(school.school_code, 'S', year, index - 35)
            student.dob = student.dob.replace(year=year - 10)
            target_class = classes[0]
            enrollment_groups[(sessions[1].id, target_class.id, section_by_group[(target_class.id, section_name)])].append(student)
            applications[student.id].target_class_id = target_class.id
    enrollments = []
    enrollment_map = {}
    for (session_id, class_id, section_id), members in enrollment_groups.items():
        for roll, student in enumerate(sorted(members, key=lambda s: (s.full_name.casefold(), str(s.id))), 1):
            enrollment = StudentEnrollment(id=identifier(f'enrollment/{session_id}/{student.id}'), school_id=school.id, student_id=student.id, academic_session_id=session_id, class_id=class_id, section_id=section_id, roll_no=roll, status=StudentStatus.ACTIVE)
            enrollments.append(enrollment)
            enrollment_map[(student.id, session_id)] = enrollment
    promotions = []
    for student in students[:36]:
        source = enrollment_map[(student.id, sessions[0].id)]
        target = enrollment_map.get((student.id, sessions[1].id))
        promotions.append(PromotionAction(id=identifier(f'rollover/{student.id}'), school_id=school.id, batch_id=identifier('rollover/batch'), source_enrollment_id=source.id, to_session_id=sessions[1].id, target_enrollment_id=target.id if target else None, action='PROMOTE' if target else 'PASS_OUT'))
    leads = [a for a in base.admissions if a.status != 'ENROLLED']
    for index, app in enumerate(leads):
        app.target_class_id = classes[index % 3].id
    admissions = [app for app, _ in links] + leads
    teacher_ids = {t.id for t in base.teachers[:6] + base.teachers[-6:]}
    teachers = [t for t in base.teachers if t.id in teacher_ids]
    for index, teacher in enumerate(teachers, 1):
        teacher.employee_code = make_human_id(school.school_code, 'T', year, index)
        teacher.email = teacher.email.rsplit('@', 1)[0] + f'@{EMAIL_DOMAIN}'
    attendance = []
    for session in sessions:
        members = [e for e in enrollments if e.academic_session_id == session.id]
        day = session.start_date
        while day <= min(session.end_date, today):
            if day.weekday() < 5:
                for index, enrollment in enumerate(members):
                    status = {0: AttendanceStatus.ABSENT, 1: AttendanceStatus.LATE, 2: AttendanceStatus.HALFDAY}.get((index + day.day) % 20, AttendanceStatus.PRESENT)
                    attendance.append(StudentAttendance(id=identifier(f'attendance/{enrollment.student_id}/{day}'), school_id=school.id, student_id=enrollment.student_id, academic_session_id=session.id, class_id=enrollment.class_id, section_id=enrollment.section_id, attendance_date=day, status=status))
            day += timedelta(days=1)
    return DemoPlan(school, sessions, classes, sections, base.subjects, teachers, [link for link in base.subject_links if link['teacher_id'] in teacher_ids], admissions, students, links, enrollments, promotions, attendance)

def fee_fixture(plan):
    components = []
    by_group = {}
    for session in plan.sessions:
        for school_class in plan.classes:
            group = {}
            rate = Decimal(150 + (int(school_class.name) - 5) * 50)
            for name, kind, amount in [('Tuition', 'MONTHLY', rate), ('Exam', 'OTHER', Decimal('300')), ('Books', 'OTHER', Decimal('500')), ('Sports', 'OTHER', Decimal('200'))]:
                component = FeeComponent(id=uuid.uuid5(plan.school.id, f'fee/{session.id}/{school_class.id}/{name}'), school_id=plan.school.id, academic_session_id=session.id, class_id=school_class.id, name=name, kind=kind, amount=amount)
                components.append(component)
                group[name] = component
            by_group[(session.id, school_class.id)] = group
    requests = []
    for enrollment in plan.enrollments:
        fees = by_group[(enrollment.academic_session_id, enrollment.class_id)]
        rate = fees['Tuition'].amount
        other = []
        if enrollment.roll_no == 1:
            tuition = rate * 12
            other = [{'component_id': fees[name].id, 'amount': fees[name].amount} for name in ['Exam', 'Books', 'Sports']]
        elif enrollment.roll_no == 2:
            tuition = Decimal('500')
            other = [{'component_id': fees['Exam'].id, 'amount': Decimal('100')}]
        elif enrollment.roll_no == 3:
            tuition = rate
            other = [{'component_id': fees['Books'].id, 'amount': Decimal('200')}]
        elif enrollment.roll_no == 5:
            tuition = rate * 6
            other = [{'component_id': fees['Exam'].id, 'amount': Decimal('300')}]
        else:
            continue
        mode = ['CASH', 'UPI_MANUAL', 'BANK_TRANSFER', 'CHEQUE'][len(requests) % 4]
        requests.append(CollectionInput(request_id=uuid.uuid5(plan.school.id, f'payment/{enrollment.id}'), enrollment_id=enrollment.id, tuition_amount=tuition, other=other, mode=mode, reference_no=None if mode == 'CASH' else f'DEMO-{len(requests) + 1:04d}'))
    return components, requests

async def seed_academic(plan, replace_seeded=False):
    from app.core.config import get_settings
    from app.core.db import SessionLocal, engine
    from app.core.redis import clear_school_cache
    settings = get_settings()
    if settings.app_env != 'development':
        raise RuntimeError('Academic demo data is allowed only in development')
    removed = []
    try:
        async with SessionLocal() as db:
            async with db.begin():
                await db.execute(text("SELECT pg_advisory_xact_lock(hashtext('campusos-demo-replacement'))"))
                schools = (await db.scalars(select(School).with_for_update())).all()
                old = [s for s in schools if s.theme_config.get('demo_seed') and (s.school_code.startswith('DEMO-') or s.theme_config['demo_seed'].get('kind') == 'academic')]
                existing = next((s for s in schools if s.school_code == plan.school.school_code), None)
                if existing and not replace_seeded:
                    print(f'{existing.school_code} exists. Skipped; use --replace-seeded to reset marked demo data.')
                    return
                if existing and existing not in old:
                    raise RuntimeError('The target school is not marked as demo data; refusing to replace it')
                role, bundle = await db.get(Role, 'GLOBAL_ADMIN'), await db.get(Bundle, 'BASIC')
                if not role or not bundle:
                    raise RuntimeError('Run python -m app.seed first')
                if replace_seeded and old:
                    removed = [(s.id, s.school_code) for s in old]
                    await db.execute(delete(School).where(School.id.in_([s.id for s in old])))
                    await db.flush()
                password = settings.dev_fixed_password if settings.dev_fixed_password_enabled else secrets.token_urlsafe(18)
                admin = await persist_plan(db, plan, bundle, role, password, admin_email=ADMIN_EMAIL)
                components, requests = fee_fixture(plan)
                db.add_all(components)
                await db.flush()
                user = SimpleNamespace(school_id=plan.school.id, id=admin.id)
                for request in requests:
                    await collect(db, user, request, commit=False)
                actual = await db.scalar(select(func.count()).select_from(StudentEnrollment).where(StudentEnrollment.school_id == plan.school.id))
                payment_count = await db.scalar(select(func.count()).select_from(FeePayment).where(FeePayment.school_id == plan.school.id))
                if actual != 72 or payment_count != len(requests):
                    raise RuntimeError('Enrollment verification failed; replacement rolled back')
            for old_id, _ in removed:
                try:
                    await clear_school_cache(str(old_id))
                except Exception:
                    pass
            print(f'Removed old demo schools: {", ".join(code for _, code in removed) or "none"}')
            print(f'Seeded {plan.school.school_code}; admin {ADMIN_EMAIL}')
            print('Password: backend/.env DEV_FIXED_PASSWORD' if settings.dev_fixed_password_enabled else f'Generated demo password: {password}')
            print(f'{plan.counts()}, fee_components: {len(components)}, fee_payments: {len(requests)}')
            print('2026-27 active; 6 students per class/section/session. Root and non-demo schools preserved.')
    finally:
        await engine.dispose()

async def update_identity():
    """Rebrand the existing annual seed school without recreating any records."""
    from app.core.config import get_settings
    from app.core.db import SessionLocal, engine
    from app.core.redis import clear_school_cache
    if get_settings().app_env != 'development':
        raise RuntimeError('Updating demo identity is allowed only in development')
    try:
        async with SessionLocal() as db:
            async with db.begin():
                candidates = (await db.scalars(select(School).where(School.school_code.in_(['DEMO-CAMPUS', DEFAULT_CODE])).with_for_update())).all()
                if len(candidates) != 1 or candidates[0].theme_config.get('demo_seed', {}).get('kind') != 'academic':
                    raise RuntimeError('Expected exactly one marked annual demo school; refusing to change unrelated schools')
                school = candidates[0]
                school.name = SCHOOL_NAME
                school.school_code = DEFAULT_CODE
                accounts = (await db.scalars(select(User).where(User.school_id == school.id))).all()
                teachers = (await db.scalars(select(Teacher).where(Teacher.school_id == school.id))).all()
                for person in [*accounts, *teachers]:
                    if person.email:
                        person.email = person.email.rsplit('@', 1)[0] + f'@{EMAIL_DOMAIN}'
                school_id = school.id
            try:
                await clear_school_cache(str(school_id))
            except Exception:
                pass
            print(f'Updated school: {SCHOOL_NAME}, code {DEFAULT_CODE}; {len(accounts)} account(s), {len(teachers)} teacher email(s) now @{EMAIL_DOMAIN}.')
            print('Passwords, student identities, enrollments, payments and receipt snapshots retained.')
    finally:
        await engine.dispose()

def main():
    parser = argparse.ArgumentParser(description='Seed academic years 2025-26 and 2026-27 with Classes 5-7, A/B and six students per group.')
    parser.add_argument('--year', type=int, default=2026, help='Start year of the current session; previous session starts one year earlier')
    parser.add_argument('--school-code', default=DEFAULT_CODE)
    parser.add_argument('--replace-seeded', action='store_true', help='Replace only marked generated demo schools, including RDHS, in one transaction')
    parser.add_argument('--update-identity', action='store_true', help='Update the existing annual demo school name/code/email domain without reseeding')
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args()
    plan = build_academic_plan(args.year, args.school_code)
    if args.preview:
        components, requests = fee_fixture(plan)
        print(plan.counts(), f'fee_components: {len(components)}, fee_payments: {len(requests)}')
        print('Preview only: no database writes.')
    elif args.update_identity:
        asyncio.run(update_identity())
    else:
        asyncio.run(seed_academic(plan, args.replace_seeded))

if __name__ == '__main__':
    main()
