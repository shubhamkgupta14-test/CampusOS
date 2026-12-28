from datetime import date
from decimal import Decimal

from fastapi import APIRouter
from sqlalchemy import func, select

from app.core.deps import DbSession, SchoolAdmin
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
        'annual': {'collected': total(current, 'total_collected'), 'due': total(current, 'session_due')},
        'monthly': {'collected': total(monthly, 'paid'), 'due': total(monthly, 'due')},
    }


@router.get('')
async def dashboard(db: DbSession, user: SchoolAdmin):
    today = date.today()
    sid = user.school_id
    sessions = (await db.scalars(select(AcademicSession).where(AcademicSession.school_id == sid).order_by(AcademicSession.start_date))).all()
    active = next((session for session in sessions if session.is_active and session.end_date >= today), None)
    async def count(model, *conditions):
        return await db.scalar(select(func.count()).select_from(model).where(model.school_id == sid, *conditions)) or 0
    counts = {'students': await count(StudentEnrollment, StudentEnrollment.academic_session_id == active.id, StudentEnrollment.status == StudentStatus.ACTIVE) if active else 0,
              'teachers': await count(Teacher), 'classes': await count(SchoolClass), 'sections': await count(Section),
              'subjects': await count(Subject), 'admissions': await count(AdmissionApplication, AdmissionApplication.status.notin_(['ENROLLED', 'REJECTED']))}
    attendance = {key: 0 for key in ['PRESENT', 'LATE', 'ABSENT', 'HALFDAY', 'UNMARKED']}
    top_students = []
    if active:
        marked = (await db.execute(select(StudentAttendance.status, func.count()).join(StudentEnrollment, (StudentEnrollment.student_id == StudentAttendance.student_id) & (StudentEnrollment.academic_session_id == StudentAttendance.academic_session_id) & (StudentEnrollment.school_id == sid)).where(StudentAttendance.school_id == sid, StudentAttendance.academic_session_id == active.id, StudentAttendance.attendance_date == today, StudentEnrollment.status == StudentStatus.ACTIVE).group_by(StudentAttendance.status))).all()
        for status, amount in marked:
            attendance[status.value] = amount
        attendance['UNMARKED'] = max(0, counts['students'] - sum(attendance.values()))
        score = func.sum(StudentResult.marks_obtained) * 100 / func.sum(StudentResult.maximum_marks)
        results = (await db.execute(select(Student.id, Student.full_name, SchoolClass.name, score.label('percentage'))
            .join(StudentEnrollment, StudentEnrollment.student_id == Student.id).join(StudentResult, StudentResult.enrollment_id == StudentEnrollment.id)
            .join(SchoolClass, SchoolClass.id == StudentEnrollment.class_id)
            .where(Student.school_id == sid, StudentEnrollment.school_id == sid, StudentResult.school_id == sid, StudentEnrollment.academic_session_id == active.id, StudentEnrollment.status == StudentStatus.ACTIVE)
            .group_by(Student.id, SchoolClass.name).order_by(score.desc(), Student.full_name).limit(5))).all()
        top_students = [dict(id=str(student_id), name=name, class_name=class_name, percentage=round(float(percentage), 1)) for student_id, name, class_name, percentage in results]
    fees_enabled = bool(await db.scalar(select(SchoolModule.school_id).where(SchoolModule.school_id == sid, SchoolModule.module_code == 'FEES_BASIC')))
    fees = fee_summary(await ledgers(db, sid) if fees_enabled and active else [], active.id if active else None, today.strftime('%Y-%m'))
    events = sorted([dict(date=value.isoformat(), title=f'{session.name} · {label}') for session in sessions for value, label in [(session.start_date, 'Session begins'), (session.end_date, 'Session ends')]], key=lambda event: event['date'])
    return dict(today=today.isoformat(), active_session=dict(id=str(active.id), name=active.name) if active else None,
                counts=counts, setup=[bool(active), counts['classes'] > 0, counts['subjects'] > 0, counts['teachers'] > 0, await count(Student) > 0],
                fees=fees, fees_enabled=fees_enabled, attendance=attendance, top_students=top_students, events=events)
