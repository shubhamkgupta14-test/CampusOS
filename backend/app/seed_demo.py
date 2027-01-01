"""Optional synthetic monthly demo data. Nothing is inserted on import or preview."""
import argparse
import asyncio
import calendar
import secrets
import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import insert, select, text

from app.modules.admissions.models import AdmissionApplication, Gender, Student, StudentStatus
from app.modules.attendance.models import AttendanceStatus, StudentAttendance
from app.modules.auth.models import Role, User
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject, ClassSubject
from app.modules.enrollments.models import PromotionAction, StudentEnrollment
from app.modules.root.models import Bundle, School, SchoolModule
from app.modules.users.models import Teacher, teacher_subjects
from app.core.human_id import make_human_id

DEFAULT_CODE = 'DEMO-MONTHLY'
ADMIN_EMAIL = 'demo.admin@example.com'
FIRST_NAMES = ['Aarav', 'Aditi', 'Anaya', 'Arjun', 'Avni', 'Dev', 'Diya', 'Ishaan', 'Kabir', 'Kiara', 'Meera', 'Neel', 'Riya', 'Sara', 'Vihaan', 'Zoya']
LAST_NAMES = ['Shah', 'Patel', 'Rao', 'Sen', 'Das', 'Roy', 'Kapoor', 'Mehta', 'Sharma', 'Singh', 'Nair', 'Bose', 'Iyer', 'Jain', 'Gupta', 'Joshi', 'Verma', 'Bhat', 'Sethi', 'Saxena', 'Malik', 'Arora', 'Rana', 'Gill', 'Saha', 'Paul', 'Khan', 'Ali', 'Kumar', 'Basu', 'Dutta', 'Suri']

@dataclass
class DemoPlan:
    school: School
    sessions: list[AcademicSession]
    classes: list[SchoolClass]
    sections: list[Section]
    subjects: list[Subject]
    teachers: list[Teacher]
    subject_links: list[dict]
    admissions: list[AdmissionApplication]
    students: list[Student]
    admission_links: list[tuple[AdmissionApplication, uuid.UUID]]
    enrollments: list[StudentEnrollment]
    promotions: list[PromotionAction]
    attendance: list[StudentAttendance]

    def counts(self):
        return {key: len(getattr(self, key)) for key in ['sessions', 'classes', 'sections', 'subjects', 'teachers', 'admissions', 'students', 'enrollments', 'promotions', 'attendance']}

def build_plan(year: int, school_code: str = DEFAULT_CODE, students_per_section: int = 8, today: date | None = None) -> DemoPlan:
    """Build an entirely in-memory fixture, with deterministic IDs and no DB access."""
    if not 2000 <= year <= 2099:
        raise ValueError('Year must be between 2000 and 2099')
    if not 2 <= students_per_section <= 30:
        raise ValueError('Students per section must be between 2 and 30')
    school_code = school_code.strip().upper()
    if not 2 <= len(school_code) <= 24 or not school_code.replace('-', '').isalnum():
        raise ValueError('School code must contain 2–24 letters, digits or hyphens')
    today = today or date.today()
    namespace = uuid.uuid5(uuid.NAMESPACE_URL, f'campusos/monthly-demo/v1/{school_code}/{year}')
    def identifier(value):
        return uuid.uuid5(namespace, value)
    school_id = identifier('school')
    school = School(id=school_id, school_code=school_code, name='Monthly Demo Campus', bundle_code='BASIC', theme_config={'preset': 'ocean_blue', 'demo_seed': {'version': 1, 'year': year}})
    sessions = []
    for index, (session_year, month) in enumerate([(year, 10), (year, 11), (year, 12), (year + 1, 1)]):
        sessions.append(AcademicSession(id=identifier(f'session/{index}'), school_id=school_id, name=f'{calendar.month_name[month]} {session_year}', start_date=date(session_year, month, 1), end_date=date(session_year, month, calendar.monthrange(session_year, month)[1]), is_active=month == 12))
    classes = [SchoolClass(id=identifier(f'class/{grade}'), school_id=school_id, name=str(grade), display_order=grade) for grade in range(5, 13)]
    sections = [Section(id=identifier(f'section/{grade.name}/{name}'), school_id=school_id, class_id=grade.id, name=name) for grade in classes for name in ['A', 'B']]
    subjects = [Subject(id=identifier(f'subject/{code}'), school_id=school_id, code=code, name=name) for code, name in [('ENG', 'English'), ('MATH', 'Mathematics'), ('SCI', 'Science'), ('HIST', 'History'), ('COMP', 'Computer Science'), ('HINDI', 'Hindi')]]
    teachers = []
    subject_links = []
    for index in range(len(sections) + len(subjects)):
        section = sections[index] if index < len(sections) else None
        teacher = Teacher(id=identifier(f'teacher/{index}'), school_id=school_id, employee_code=make_human_id(school_code, 'T', year, index + 1), full_name=f'{FIRST_NAMES[index % 16]} {LAST_NAMES[(index + 9) % 32]}', email=f'demo.teacher{index + 1:02d}@example.com', phone=f'+1-202-555-01{index % 100:02d}', assigned_class_id=section.class_id if section else None, assigned_section_id=section.id if section else None)
        teachers.append(teacher)
        selected_subjects = [subjects[index % len(subjects)], subjects[(index + 1) % len(subjects)]] if section else [subjects[index - len(sections)]]
        subject_links.extend({'teacher_id': teacher.id, 'subject_id': subject.id} for subject in selected_subjects)
    admissions = []
    students = []
    admission_links = []
    placements = {}
    groups = [(section.class_id, section.id, students_per_section) for section in sections] + [(classes[0].id, None, 4)]
    for class_id, section_id, count in groups:
        grade = int(next(c.name for c in classes if c.id == class_id))
        for _ in range(count):
            index = len(students)
            name = f'{FIRST_NAMES[index % 16]} {LAST_NAMES[(index // 16) % 32]}'
            guardian = f'Guardian {LAST_NAMES[(index // 16) % 32]}'
            phone = f'+1-202-555-01{index % 100:02d}'
            application = AdmissionApplication(id=identifier(f'admission/enrolled/{index}'), school_id=school_id, full_name=name, guardian_name=guardian, guardian_phone=phone, target_class_id=class_id, status='FINAL_ENROLLED', documents_checked=True, details={'demo': True})
            student = Student(id=identifier(f'student/{index}'), school_id=school_id, admission_id=application.id, admission_no=make_human_id(school_code, 'S', year, index + 1), full_name=name, gender=[Gender.MALE, Gender.FEMALE, Gender.OTHER][index % 3], dob=date(year - grade - 5, index % 12 + 1, index % 27 + 1), guardian_name=guardian, guardian_phone=phone)
            admissions.append(application)
            students.append(student)
            admission_links.append((application, student.id))
            placements[student.id] = (class_id, section_id)
    for status in ['PENDING', 'APPROVED', 'REJECTED']:
        for index in range(5):
            admissions.append(AdmissionApplication(id=identifier(f'admission/{status}/{index}'), school_id=school_id, full_name=f'{FIRST_NAMES[index]} Demo {status.title()}', guardian_name=f'Demo Guardian {index + 1}', guardian_phone=f'+1-202-555-01{index:02d}', target_class_id=classes[index % len(classes)].id, status=status, documents_checked=status == 'APPROVED', details={'demo': True}))
    enrollments = []
    by_student_session = {}
    for session in sessions[:3]:
        counters = defaultdict(int)
        for student in sorted(students, key=lambda s: (s.full_name.casefold(), str(s.id))):
            group = placements[student.id]
            counters[group] += 1
            enrollment = StudentEnrollment(id=identifier(f'enrollment/{session.id}/{student.id}'), school_id=school_id, student_id=student.id, academic_session_id=session.id, class_id=group[0], section_id=group[1], roll_no=counters[group], status=StudentStatus.ACTIVE)
            enrollments.append(enrollment)
            by_student_session[(student.id, session.id)] = enrollment
    promotions = []
    for source_session, target_session in zip(sessions[:2], sessions[1:3]):
        for student in students:
            promotions.append(PromotionAction(id=identifier(f'promotion/{source_session.id}/{student.id}'), school_id=school_id, batch_id=identifier(f'batch/{source_session.id}'), source_enrollment_id=by_student_session[(student.id, source_session.id)].id, to_session_id=target_session.id, target_enrollment_id=by_student_session[(student.id, target_session.id)].id, action='DETAIN'))
    attendance = []
    for session in sessions[:3]:
        day = session.start_date
        while day <= min(session.end_date, today):
            if day.weekday() < 5:
                for index, student in enumerate(students):
                    enrollment = by_student_session[(student.id, session.id)]
                    pattern = (index + day.day) % 20
                    status = {0: AttendanceStatus.ABSENT, 1: AttendanceStatus.LATE, 2: AttendanceStatus.HALFDAY}.get(pattern, AttendanceStatus.PRESENT)
                    attendance.append(StudentAttendance(id=identifier(f'attendance/{day}/{student.id}'), school_id=school_id, student_id=student.id, academic_session_id=session.id, class_id=enrollment.class_id, section_id=enrollment.section_id, attendance_date=day, status=status))
            day += timedelta(days=1)
    return DemoPlan(school, sessions, classes, sections, subjects, teachers, subject_links, admissions, students, admission_links, enrollments, promotions, attendance)

async def persist_plan(db, plan, bundle, role, password, *, admin_email=ADMIN_EMAIL):
    """Insert a fixture into the caller's transaction; never commit here."""
    from app.core.security import hash_password
    from app.modules.root.service import THEMES
    plan.school.theme_config = {**THEMES['ocean_blue'], **plan.school.theme_config}
    db.add(plan.school)
    await db.flush()
    admin = User(school_id=plan.school.id, email=admin_email, full_name='Demo Global Admin', password_hash=hash_password(password), must_set_password=False, invitation_accepted_at=datetime.now(UTC), roles=[role])
    db.add(admin)
    db.add_all(SchoolModule(school_id=plan.school.id, module_code=module.code) for module in bundle.modules)
    db.add_all([*plan.sessions, *plan.classes, *plan.subjects])
    await db.flush()
    db.add_all(ClassSubject(id=uuid.uuid5(plan.school.id,f'class-subject/{session.id}/{school_class.id}/{subject.id}'),school_id=plan.school.id,academic_session_id=session.id,class_id=school_class.id,subject_id=subject.id) for session in plan.sessions for school_class in plan.classes for subject in plan.subjects)
    db.add_all(plan.sections)
    await db.flush()
    db.add_all([*plan.teachers, *plan.admissions])
    await db.flush()
    db.add_all(plan.students)
    await db.flush()
    for admission, student_id in plan.admission_links:
        admission.student_id = student_id
    db.add_all(plan.enrollments)
    await db.flush()
    db.add_all(plan.promotions)
    db.add_all(plan.attendance)
    await db.execute(insert(teacher_subjects), plan.subject_links)
    await db.flush()
    return admin

async def seed_demo(plan: DemoPlan) -> bool:
    # Keep runtime settings and the DB engine out of preview / fixture construction.
    from app.core.config import get_settings
    from app.core.db import SessionLocal, engine
    settings = get_settings()
    if settings.app_env != 'development':
        raise RuntimeError('Demo data is allowed only with APP_ENV=development')
    try:
        async with SessionLocal() as db:
            async with db.begin():
                await db.execute(text('SELECT pg_advisory_xact_lock(hashtext(:code))'), {'code': f'campusos-demo/{plan.school.school_code}'})
                if await db.scalar(select(School.id).where(School.school_code == plan.school.school_code)):
                    print(f'{plan.school.school_code} already exists. Skipped; no data changed. Choose another --school-code for a fresh fixture.')
                    return False
                role = await db.get(Role, 'GLOBAL_ADMIN')
                bundle = await db.get(Bundle, 'BASIC')
                if not role or not bundle:
                    raise RuntimeError('Run python -m app.seed first to create roles and bundles')
                password = settings.dev_fixed_password if settings.dev_fixed_password_enabled else secrets.token_urlsafe(18)
                await persist_plan(db, plan, bundle, role, password)
            print(f'Seeded {plan.school.school_code}. School login: {ADMIN_EMAIL}')
            print('Password: backend/.env DEV_FIXED_PASSWORD' if settings.dev_fixed_password_enabled else f'Generated demo password: {password}')
            print('December is active. January is empty for rollover. Existing schools and Root were unchanged.')
            return True
    finally:
        await engine.dispose()

def main():
    parser = argparse.ArgumentParser(description='Create an isolated development demo school with Oct–Jan monthly sessions.')
    parser.add_argument('--year', type=int, default=date.today().year, help='October–December year; January uses the following year')
    parser.add_argument('--school-code', default=DEFAULT_CODE)
    parser.add_argument('--students-per-section', type=int, default=8)
    parser.add_argument('--preview', action='store_true', help='Print the fixture summary without connecting to the database')
    args = parser.parse_args()
    try:
        plan = build_plan(args.year, args.school_code, args.students_per_section)
        print(f'Demo school: {plan.school.school_code}')
        for session in plan.sessions:
            print(f'{session.name}: {session.start_date} to {session.end_date}' + (' [ACTIVE]' if session.is_active else ''))
        print(', '.join(f'{name}: {count}' for name, count in plan.counts().items()))
        if args.preview:
            print('Preview only. No database connection or writes.')
        else:
            asyncio.run(seed_demo(plan))
    except (ValueError, RuntimeError) as exc:
        parser.exit(1, f'{exc}\n')

if __name__ == '__main__':
    main()
