from app.modules.attendance.models import TeacherAttendance
from app.modules.events.models import SchoolEvent
from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter
from sqlalchemy import func, select

from app.core.permissions import allowed
from app.modules.fees.models import FeePayment
from app.core.deps import DbSession, SchoolAccess
from app.modules.admissions.models import AdmissionApplication, Student, StudentResult, StudentStatus
from app.modules.attendance.models import StudentAttendance
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject
from app.modules.enrollments.models import StudentEnrollment
from app.modules.fees.service import ledgers
from app.modules.root.models import SchoolModule
from app.modules.users.models import Teacher

router = APIRouter(prefix='/school/dashboard', tags=['School dashboard'])


def fee_summary(rows, session_id, month_key):
    current = [row for row in rows if row['academic_session_id'] == str(session_id)]
    monthly = [month for row in current for month in row['months'] if month['key'] == month_key]
    def total(items, key):
        return str(sum((Decimal(item[key]) for item in items), Decimal('0.00')))
    return {
        'annual': {'collected': total(current, 'total_collected'), 'due': str(sum((Decimal(row.get('enrollment_due', row['session_due'])) for row in current), Decimal('0.00')))},
        'monthly': {'collected': str(sum((Decimal(m.get('collected',m['paid'])) for m in monthly),Decimal('0.00'))), 'due': total(monthly, 'due')},
    }


@router.get('')
async def dashboard(db: DbSession, user: SchoolAccess):
    today = date.today()
    sid = user.school_id
    role = getattr(user, 'role', 'GLOBAL_ADMIN')
    full = role in {'GLOBAL_ADMIN', 'VIEWER'}
    sessions = (await db.scalars(select(AcademicSession).where(AcademicSession.school_id == sid).order_by(AcademicSession.start_date))).all()
    active = next((session for session in sessions if session.is_active and session.end_date >= today), None)
    async def count(model, *conditions):
        return await db.scalar(select(func.count()).select_from(model).where(model.school_id == sid, *conditions)) or 0
    counts = {'students': await count(StudentEnrollment, StudentEnrollment.academic_session_id == active.id, StudentEnrollment.status == StudentStatus.ACTIVE) if active else 0,
              'teachers': await count(Teacher), 'classes': await count(SchoolClass), 'sections': await count(Section),
              'subjects': await count(Subject), 'admissions': await count(AdmissionApplication, AdmissionApplication.status.notin_(['FINAL_ENROLLED', 'REJECTED']))}
    attendance = {key: 0 for key in ['PRESENT', 'LATE', 'ABSENT', 'HALFDAY', 'UNMARKED']}
    teacher_attendance = {key:0 for key in attendance}
    if allowed(role,'attendance'):
        teacher_counts=(await db.execute(select(TeacherAttendance.status,func.count()).where(TeacherAttendance.school_id==sid,TeacherAttendance.attendance_date==today).group_by(TeacherAttendance.status))).all()
        for status,amount in teacher_counts:
            teacher_attendance[status]=amount
        teacher_attendance['UNMARKED']=max(0,counts['teachers']-sum(teacher_attendance.values()))
    top_students = []
    if active and allowed(role, 'attendance'):
        marked = (await db.execute(select(StudentAttendance.status, func.count()).join(StudentEnrollment, (StudentEnrollment.student_id == StudentAttendance.student_id) & (StudentEnrollment.academic_session_id == StudentAttendance.academic_session_id) & (StudentEnrollment.school_id == sid)).where(StudentAttendance.school_id == sid, StudentAttendance.academic_session_id == active.id, StudentAttendance.attendance_date == today, StudentEnrollment.status == StudentStatus.ACTIVE).group_by(StudentAttendance.status))).all()
        for status, amount in marked:
            attendance['ABSENT' if status.value == 'LEAVE' else status.value] += amount
        attendance['UNMARKED'] = max(0, counts['students'] - sum(attendance.values()))
    if active and full:
        score = func.sum(StudentResult.marks_obtained) * 100 / func.sum(StudentResult.maximum_marks)
        results = (await db.execute(select(Student.id, Student.full_name, SchoolClass.name, score.label('percentage'))
            .join(StudentEnrollment, StudentEnrollment.student_id == Student.id).join(StudentResult, StudentResult.enrollment_id == StudentEnrollment.id)
            .join(SchoolClass, SchoolClass.id == StudentEnrollment.class_id)
            .where(Student.school_id == sid, StudentEnrollment.school_id == sid, StudentResult.school_id == sid, StudentEnrollment.academic_session_id == active.id, StudentEnrollment.status == StudentStatus.ACTIVE)
            .group_by(Student.id, SchoolClass.name).order_by(score.desc(), Student.full_name).limit(5))).all()
        top_students = [dict(id=str(student_id), name=name, class_name=class_name, percentage=round(float(percentage), 1)) for student_id, name, class_name, percentage in results]
    fees_enabled = allowed(role, 'fees') and bool(await db.scalar(select(SchoolModule.school_id).where(SchoolModule.school_id == sid, SchoolModule.module_code == 'FEES_BASIC')))
    fees = fee_summary(await ledgers(db, sid) if fees_enabled and active else [], active.id if active else None, today.strftime('%Y-%m'))
    events = sorted([dict(date=value.isoformat(), title=f'{session.name} · {label}') for session in sessions for value, label in [(session.start_date, 'Session begins')]], key=lambda event: event['date'])
    calendar_entries = (await db.scalars(select(SchoolEvent).where(SchoolEvent.school_id == sid))).all()
    events.extend(dict(date=entry.start_date.isoformat(), title=entry.title + (' (Holiday)' if entry.is_holiday else '')) for entry in calendar_entries)
    events.sort(key=lambda event: event['date'])
    summary = dict(today=today.isoformat(), active_session=dict(id=str(active.id), name=active.name) if active else None,
                counts=counts, setup=[bool(active), counts['classes'] > 0, counts['subjects'] > 0, counts['teachers'] > 0, await count(Student) > 0],
                fees=fees, fees_enabled=fees_enabled, attendance=attendance, teacher_attendance=teacher_attendance, top_students=top_students, events=events)

    if not full:
        fields = {'CLASS_TEACHER': {'students', 'classes', 'sections'}, 'OFFICE_CLERK': {'students', 'admissions'}, 'FEE_COLLECTOR': {'students'}, 'ACADEMIC_CONTROLLER': {'students', 'teachers', 'classes', 'sections', 'subjects'}}.get(role, set())
        summary['counts'] = {key: value for key, value in counts.items() if key in fields}
        if role!='ACADEMIC_CONTROLLER':
            summary['setup'] = []
    summary['role'] = role
    if role == 'CLASS_TEACHER':
        summary['recent_absent_count'] = await db.scalar(select(func.count()).select_from(StudentAttendance).where(StudentAttendance.school_id == sid, StudentAttendance.academic_session_id == active.id, StudentAttendance.attendance_date.between(today - timedelta(days=6), today), StudentAttendance.status.in_(['ABSENT', 'LEAVE']))) if active else 0
        groups = (await db.execute(select(SchoolClass.id, SchoolClass.name, Section.id, Section.name).outerjoin(Section, Section.class_id == SchoolClass.id).where(SchoolClass.school_id == sid).order_by(SchoolClass.name, Section.name))).all()
        summary['groups'] = [dict(class_id=str(cid), class_name=name, section_id=str(secid) if secid else None, section_name=section) for cid, name, secid, section in groups]
    if role == 'OFFICE_CLERK':
        stages = (await db.execute(select(AdmissionApplication.status, func.count()).where(AdmissionApplication.school_id == sid).group_by(AdmissionApplication.status))).all()
        summary['admission_counts'] = dict(stages)
        recent = (await db.scalars(select(AdmissionApplication).where(AdmissionApplication.school_id == sid).order_by(AdmissionApplication.created_at.desc()).limit(5))).all()
        summary['recent_admissions'] = [dict(id=str(row.id), name=row.full_name, status=row.status) for row in recent]
    if role == 'FEE_COLLECTOR':
        summary['today_collected'] = str(await db.scalar(select(func.coalesce(func.sum(FeePayment.amount), 0)).where(FeePayment.school_id == sid, func.date(FeePayment.paid_at) == today))) if fees_enabled else '0.00'
    return summary
