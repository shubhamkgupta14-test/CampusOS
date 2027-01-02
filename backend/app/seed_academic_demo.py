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
from app.seed_demo import DemoPlan, build_plan, persist_plan, FIRST_NAMES, LAST_NAMES
from app.modules.auth.models import Role, User
from app.modules.users.models import Teacher
from app.modules.root.models import School, Bundle
from app.modules.core_setup.models import AcademicSession, SchoolClass
from app.modules.admissions.models import Student, StudentStatus, StudentResult
from app.modules.admissions.profile_schemas import EnrollmentProfile
from app.modules.users.profile_schemas import TeacherProfileFields
from app.modules.enrollments.models import StudentEnrollment, PromotionAction
from app.modules.attendance.models import StudentAttendance, AttendanceStatus
from app.modules.fees.models import FeeComponent, FeePayment
from app.modules.fees.schemas import CollectionInput
from app.modules.fees.service import collect
from app.core.human_id import make_human_id
from app.modules.timetable.models import TimetablePlan, TimetableSlot
from app.modules.timetable.schemas import TimetableGenerate
from app.modules.timetable.service import generate_schedule, schedule_configuration

DEFAULT_CODE = 'RDHS'
SCHOOL_NAME = 'R D H S School'
EMAIL_DOMAIN = 'rdhs.com'
ADMIN_EMAIL = f'demo.admin@{EMAIL_DOMAIN}'


def student_profile_fixture(index, first_class, joining_year=2026):
    """Twelve synthetic families with four children across classes/sessions.

    The leading-zero identifiers are fictional 12-digit test values, not issued
    Aadhaar numbers. No personal data or documents are fetched from any source.
    """
    family = index % 12
    surname = LAST_NAMES[family]
    return EnrollmentProfile(
        aadhaar=f'000001{index + 1:06d}',
        father_name=f'{FIRST_NAMES[(family * 2 + 3) % len(FIRST_NAMES)]} {surname}',
        father_aadhaar=f'000002{family + 1:06d}',
        mother_name=f'{FIRST_NAMES[(family * 2 + 4) % len(FIRST_NAMES)]} {surname}',
        mother_aadhaar=f'000003{family + 1:06d}',
        address=f'Demo residence {family + 1}, Sample Road, Demo Nagar',
        blood_group=['A+', 'B+', 'O+', 'AB+', 'A-', 'B-', 'O-', 'AB-'][index % 8],
        emergency_contact_name=f'Family contact {surname}',
        emergency_contact_phone=f'999000{family + 1:04d}',
        previous_school_name=f'Sample Primary School {family % 3 + 1}',
        previous_school_address=f'Sample school lane {family % 3 + 1}, Demo Nagar',
        previous_class=str(int(first_class) - 1),
        previous_marks=f'{65 + index % 26}% overall',
        previous_schools=[dict(school_name=f'Sample Preparatory School {family % 3 + 1}', address='Sample school lane, Demo Nagar', class_name='Preparatory', start_year=joining_year - 4, end_year=joining_year - 2, marks='Completed'),
            dict(school_name=f'Sample Primary School {family % 3 + 1}', address='Sample school lane, Demo Nagar', class_name=str(int(first_class) - 1), start_year=joining_year - 2, end_year=joining_year, marks=f'{65 + index % 26}% overall')],
    ).model_dump(mode='json')


def build_academic_plan(year=2026, school_code=DEFAULT_CODE, today=None):
    today = today or date.today()
    base = build_plan(year, school_code, students_per_section=6, today=date(year, 1, 1))
    namespace = uuid.uuid5(uuid.NAMESPACE_URL, f'campusos/academic-demo/v1/{base.school.school_code}/{year}')
    def identifier(value):
        return uuid.uuid5(namespace, value)
    school = base.school
    school.name = SCHOOL_NAME
    school.theme_config['demo_seed'] = {'version': 4, 'kind': 'academic', 'year': year}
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
        first_class = classes[source_index].name if index < 36 else classes[0].name
        student.profile_data = student_profile_fixture(index, first_class, year - 1 if index < 36 else year)
        student.guardian_name = student.profile_data['father_name']
        student.guardian_phone = student.profile_data['emergency_contact_phone']
        applications[student.id].guardian_name = student.guardian_name
        applications[student.id].guardian_phone = student.guardian_phone
    enrollments = []
    enrollment_map = {}
    for (session_id, class_id, section_id), members in enrollment_groups.items():
        for roll, student in enumerate(sorted(members, key=lambda s: (s.full_name.casefold(), str(s.id))), 1):
            enrollment = StudentEnrollment(id=identifier(f'enrollment/{session_id}/{student.id}'), school_id=school.id, student_id=student.id, academic_session_id=session_id, class_id=class_id, section_id=section_id, roll_no=roll, status=StudentStatus.ACTIVE, remarks='Current session: attendance and learning progress reviewed by the class teacher.' if session_id == sessions[1].id else '')
            enrollments.append(enrollment)
            enrollment_map[(student.id, session_id)] = enrollment
    promotions = []
    for student in students[:36]:
        source = enrollment_map[(student.id, sessions[0].id)]
        target = enrollment_map.get((student.id, sessions[1].id))
        source.remarks = f'Completed the session and promoted to {sessions[1].name}.' if target else 'Completed Class 7 and passed out of this school.'
        promotions.append(PromotionAction(id=identifier(f'rollover/{student.id}'), school_id=school.id, batch_id=identifier('rollover/batch'), source_enrollment_id=source.id, to_session_id=sessions[1].id, target_enrollment_id=target.id if target else None, action='PROMOTE' if target else 'PASS_OUT'))
    leads = [a for a in base.admissions if a.status != 'FINAL_ENROLLED']
    for index, app in enumerate(leads):
        app.target_class_id = classes[index % 3].id
    admissions = [app for app, _ in links] + leads
    teacher_ids = {t.id for t in base.teachers[:6] + base.teachers[-6:]}
    teachers = [t for t in base.teachers if t.id in teacher_ids]
    for index, teacher in enumerate(teachers, 1):
        teacher.employee_code = make_human_id(school.school_code, 'T', year, index)
        teacher.email = teacher.email.rsplit('@', 1)[0] + f'@{EMAIL_DOMAIN}'
        teacher.eligible_class_ids = [str(teacher.assigned_class_id)] if teacher.assigned_class_id else [str(item.id) for item in classes]
        teacher.eligible_class_sections = [dict(class_id=str(c.id),section_id=str(sec.id)) for c in classes for sec in sections if sec.class_id==c.id and str(c.id) in teacher.eligible_class_ids and (not teacher.assigned_section_id or sec.id==teacher.assigned_section_id)]
        teacher.profile_data = TeacherProfileFields(dob=date(year - 35 - index % 8, index % 12 + 1, index % 27 + 1), gender='FEMALE' if index % 2 else 'MALE',
            joining_date=date(year, 7, 1), designation='Class teacher' if teacher.assigned_class_id else 'Subject specialist', employment_type='FULL_TIME',
            qualifications='B.Ed., M.A.' if index % 2 else 'B.Ed., M.Sc.', specialization=base.subjects[(index - 1) % len(base.subjects)].name,
            address=f'Demo teacher residence {index}, Sample Road', blood_group=['O+', 'A+', 'B+', 'AB+'][index % 4], emergency_contact_name=f'Demo emergency contact {index}', emergency_contact_phone=f'999100{index:04d}',
            experience=[dict(school_name='Sample Public School', designation='Assistant teacher', start_year=year - 8, end_year=year - 5, subjects='Mathematics, Science', remarks='Synthetic previous employment'),
                dict(school_name='Sample Academy', designation='Subject teacher', start_year=year - 5, end_year=year - 1, subjects='Assigned subject specialization', remarks='Synthetic previous employment')]).model_dump(mode='json')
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


def student_records_fixture(plan, today=None):
    """Build subject results and actual conflict-checked schedules without DB access."""
    today = today or date.today()
    student_indexes = {student.id: index for index, student in enumerate(plan.students)}
    sessions = {session.id: session for session in plan.sessions}
    results = []
    for enrollment in plan.enrollments:
        session = sessions[enrollment.academic_session_id]
        assessments = [('Half-yearly examination', date(session.start_date.year, 12, 15)), ('Annual examination', date(session.end_date.year, 6, 15))]
        for assessment_index, (assessment, assessed_on) in enumerate(assessments):
            if assessed_on > min(today, session.end_date):
                continue
            for subject_index, subject in enumerate(plan.subjects):
                score = 45 + (student_indexes[enrollment.student_id] * 7 + subject_index * 9 + session.start_date.year * 5 + assessment_index * 3) % 54
                remark = 'Excellent progress.' if score >= 85 else 'Steady progress.' if score >= 60 else 'Additional practice recommended.'
                results.append(StudentResult(id=uuid.uuid5(plan.school.id, f'result/{enrollment.id}/{subject.id}/{assessment}'), school_id=plan.school.id, enrollment_id=enrollment.id, subject_id=subject.id, assessment_name=assessment, marks_obtained=Decimal(score), maximum_marks=Decimal(100), remarks=remark))
    session = next(item for item in plan.sessions if item.is_active)
    subject_links = {(link['teacher_id'], link['subject_id']) for link in plan.subject_links}
    requirements = [dict(class_id=section.class_id, section_id=section.id, subject_id=subject.id, teacher_id=None, periods_per_week=3) for section in plan.sections for subject in plan.subjects]
    payload = TimetableGenerate(academic_session_id=session.id, weekdays=[0, 1, 2, 3, 4], periods_per_day=6, start_time='09:00', period_duration=40, lunch_after_period=3, lunch_duration=30, requirements=requirements)
    from app.modules.users.eligibility import can_teach_class
    options={(subject.id,school_class.id,section.id):[teacher.id for teacher in plan.teachers if (teacher.id,subject.id) in subject_links and can_teach_class(teacher,school_class.id,section.id)] for subject in plan.subjects for school_class in plan.classes for section in plan.sections if section.class_id==school_class.id}
    class_teachers={(section.class_id,section.id):next(t.id for t in plan.teachers if t.assigned_class_id==section.class_id and t.assigned_section_id==section.id) for section in plan.sections}
    generated = generate_schedule(payload, [], options, class_teachers)
    slots = [TimetableSlot(id=uuid.uuid5(plan.school.id, f'timetable/{session.id}/{slot["class_id"]}/{slot["section_id"]}/{slot["weekday"]}/{slot["period_number"]}'), school_id=plan.school.id, academic_session_id=session.id, **slot) for slot in generated]
    plans = [TimetablePlan(id=uuid.uuid5(plan.school.id, f'timetable-plan/{session.id}/{section.id}'), school_id=plan.school.id, academic_session_id=session.id, class_id=section.class_id, section_id=section.id, configuration=schedule_configuration(payload)) for section in plan.sections]
    return results, plans, slots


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


def legacy_annual_plan(school_id, school_code):
    """Find the original generated identity, including DEMO-CAMPUS renamed RDHS.

    A matching school ID alone is not proof of ownership. Callers must also
    verify the session, class, student and enrollment IDs against the database.
    """
    codes = [school_code]
    if school_code == DEFAULT_CODE:
        codes.append('DEMO-CAMPUS')
    for code in codes:
        for year in range(2000, 2100):
            namespace = uuid.uuid5(uuid.NAMESPACE_URL, f'campusos/monthly-demo/v1/{code}/{year}')
            if uuid.uuid5(namespace, 'school') == school_id:
                return build_academic_plan(year, code, today=date(year - 1, 1, 1))
    return None


async def recoverable_seed_marker(db, school):
    """Read-only recognition: require all original generated identity records.

    Display names, email addresses and record counts are never sufficient.
    Additional manually entered records do not establish ownership or prevent
    recovery; resetting a recognized demo still deletes all records it owns.
    """
    if (school.theme_config or {}).get('demo_seed') is not None:
        return None
    expected = legacy_annual_plan(school.id, school.school_code)
    if expected is None:
        return None
    for model, records in [(AcademicSession, expected.sessions), (SchoolClass, expected.classes), (Student, expected.students), (StudentEnrollment, expected.enrollments)]:
        expected_ids = {record.id for record in records}
        actual_ids = set((await db.scalars(select(model.id).where(model.school_id == school.id, model.id.in_(expected_ids)))).all())
        if actual_ids != expected_ids:
            return None
    return dict(kind='academic', year=expected.school.theme_config['demo_seed']['year'], recovered=True, original_school_code=expected.school.school_code)


def marked_demo_school(school):
    marker = (school.theme_config or {}).get('demo_seed')
    return isinstance(marker, dict) and bool(marker) and (school.school_code.startswith('DEMO-') or marker.get('kind') == 'academic')


async def repair_seed_marker(school_code=DEFAULT_CODE):
    """Restore only a proven legacy seed marker; never recreate tenant records."""
    from app.core.config import get_settings
    from app.core.db import SessionLocal, engine
    if get_settings().app_env != 'development':
        raise RuntimeError('Repairing demo metadata is allowed only in development')
    try:
        async with SessionLocal() as db:
            async with db.begin():
                await db.execute(text("SELECT pg_advisory_xact_lock(hashtext('campusos-demo-replacement'))"))
                school = await db.scalar(select(School).where(School.school_code == school_code.strip().upper()).with_for_update())
                if school is None:
                    raise RuntimeError('School not found; no seed marker was changed')
                if marked_demo_school(school):
                    print(f'{school.school_code} already has a demo marker; no data changed.')
                    return
                marker = await recoverable_seed_marker(db, school)
                if marker is None:
                    raise RuntimeError('Generated seed ownership could not be verified; no data changed. Use a different --school-code for a fresh demo school.')
                school.theme_config = {**(school.theme_config or {}), 'demo_seed': marker}
        print(f'Restored the verified seed marker for {school.school_code} (original code {marker["original_school_code"]}).')
        print('School details, theme, accounts, students, session history, fees and timetables were preserved. Rerun --replace-seeded only when you want to reset demo data.')
    finally:
        await engine.dispose()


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
                old = [s for s in schools if marked_demo_school(s)]
                existing = next((s for s in schools if s.school_code == plan.school.school_code), None)
                if existing and not replace_seeded:
                    print(f'{existing.school_code} exists. Skipped; use --replace-seeded to reset marked demo data.')
                    return
                if existing and existing not in old:
                    if await recoverable_seed_marker(db, existing) is None:
                        raise RuntimeError('The target school is not marked as demo data and generated ownership could not be verified; refusing to replace it. Use a different --school-code for a fresh demo school.')
                    old.append(existing)
                role, bundle = await db.get(Role, 'GLOBAL_ADMIN'), await db.get(Bundle, 'BASIC')
                if not role or not bundle:
                    raise RuntimeError('Run python -m app.seed first')
                if replace_seeded and old:
                    removed = [(s.id, s.school_code) for s in old]
                    await db.execute(delete(School).where(School.id.in_([s.id for s in old])))
                    await db.flush()
                password = settings.dev_fixed_password if settings.dev_fixed_password_enabled else secrets.token_urlsafe(18)
                admin = await persist_plan(db, plan, bundle, role, password, admin_email=ADMIN_EMAIL)
                results, timetable_plans, timetable_slots = student_records_fixture(plan)
                db.add_all([*results, *timetable_plans, *timetable_slots])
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
                for model, expected in [(StudentResult, len(results)), (TimetablePlan, len(timetable_plans)), (TimetableSlot, len(timetable_slots))]:
                    count = await db.scalar(select(func.count()).select_from(model).where(model.school_id == plan.school.id))
                    if count != expected:
                        raise RuntimeError('Student record/timetable verification failed; replacement rolled back')
            for old_id, _ in removed:
                try:
                    await clear_school_cache(str(old_id))
                except Exception:
                    pass
            print(f'Removed old demo schools: {", ".join(code for _, code in removed) or "none"}')
            print(f'Seeded {plan.school.school_code}; admin {ADMIN_EMAIL}')
            print('Password: backend/.env DEV_FIXED_PASSWORD' if settings.dev_fixed_password_enabled else f'Generated demo password: {password}')
            print(f'{plan.counts()}, fee_components: {len(components)}, fee_payments: {len(requests)}')
            print(f'Student results: {len(results)}; family groups: 12; timetable plans: {len(timetable_plans)}; scheduled periods: {len(timetable_slots)}. Documents remain empty.')
            print(f'{next(session.name for session in plan.sessions if session.is_active)} active; 6 students per class/section/session. Root and non-demo schools preserved.')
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
    parser.add_argument('--repair-seed-marker', action='store_true', help='Restore a missing marker only after verifying original generated IDs; preserves all school records')
    parser.add_argument('--preview', action='store_true')
    args = parser.parse_args()
    if args.repair_seed_marker:
        if args.replace_seeded or args.update_identity or args.preview:
            parser.error('--repair-seed-marker cannot be combined with reset, identity-update or preview flags')
        asyncio.run(repair_seed_marker(args.school_code))
        return
    plan = build_academic_plan(args.year, args.school_code)
    if args.preview:
        components, requests = fee_fixture(plan)
        results, plans, slots = student_records_fixture(plan)
        print(plan.counts(), f'fee_components: {len(components)}, fee_payments: {len(requests)}')
        print(f'Complete student profiles: {len(plan.students)}; family groups: 12; subject results: {len(results)}; timetable plans: {len(plans)}; scheduled periods: {len(slots)}; documents: 0')
        print('Preview only: no database writes.')
    elif args.update_identity:
        asyncio.run(update_identity())
    else:
        asyncio.run(seed_academic(plan, args.replace_seeded))

if __name__ == '__main__':
    main()
