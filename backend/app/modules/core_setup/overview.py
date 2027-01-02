import uuid
from datetime import date
from fastapi import APIRouter, HTTPException
from sqlalchemy import select, func
from app.core.deps import DbSession, SchoolAccess
from app.modules.core_setup.models import SchoolClass, Section, AcademicSession, Subject, ClassSubject
from app.modules.enrollments.models import StudentEnrollment, ClassMonitor
from app.modules.admissions.models import Student
from app.modules.users.models import Teacher, teacher_subjects
from app.modules.timetable.models import TimetableSlot

router=APIRouter(prefix='/school/setup',tags=['Academic overviews'])


@router.get('/classes/overview')
async def class_overview(db: DbSession,user: SchoolAccess):
    classes=(await db.scalars(select(SchoolClass).where(SchoolClass.school_id==user.school_id).order_by(SchoolClass.name))).all()
    sections=(await db.scalars(select(Section).where(Section.school_id==user.school_id).order_by(Section.name))).all()
    teachers=(await db.scalars(select(Teacher).where(Teacher.school_id==user.school_id))).all()
    counts=dict(((cid,sid),count) for cid,sid,count in (await db.execute(select(StudentEnrollment.class_id,StudentEnrollment.section_id,func.count()).join(AcademicSession,AcademicSession.id==StudentEnrollment.academic_session_id).where(StudentEnrollment.school_id==user.school_id,AcademicSession.is_active.is_(True),AcademicSession.end_date>=date.today(),StudentEnrollment.status=='ACTIVE').group_by(StudentEnrollment.class_id,StudentEnrollment.section_id))).all())
    monitors=dict(((cid,sid),name) for cid,sid,name in (await db.execute(select(ClassMonitor.class_id,ClassMonitor.section_id,Student.full_name).join(StudentEnrollment,StudentEnrollment.id==ClassMonitor.enrollment_id).join(Student,Student.id==StudentEnrollment.student_id).join(AcademicSession,AcademicSession.id==ClassMonitor.academic_session_id).where(ClassMonitor.school_id==user.school_id,AcademicSession.is_active.is_(True),AcademicSession.end_date>=date.today()))).all())
    subject_counts=dict((await db.execute(select(ClassSubject.class_id,func.count()).join(AcademicSession,AcademicSession.id==ClassSubject.academic_session_id).where(ClassSubject.school_id==user.school_id,AcademicSession.is_active.is_(True),AcademicSession.end_date>=date.today()).group_by(ClassSubject.class_id))).all())
    result=[]
    for school_class in classes:
        for section in [s for s in sections if s.class_id==school_class.id] or [None]:
            sid=section.id if section else None
            result.append(dict(id=str(sid or school_class.id),class_id=str(school_class.id),section_id=str(sid) if sid else None,name=school_class.name,section=section.name if section else '',class_teacher=', '.join(t.full_name for t in teachers if t.assigned_class_id==school_class.id and t.assigned_section_id==sid) or '-',monitor=monitors.get((school_class.id,sid),'-'),student_count=counts.get((school_class.id,sid),0),subject_count=subject_counts.get(school_class.id,0)))
    return result


@router.get('/subjects/{subject_id}/details')
async def subject_details(subject_id:uuid.UUID,db:DbSession,user:SchoolAccess):
    subject=await db.scalar(select(Subject).where(Subject.id==subject_id,Subject.school_id==user.school_id))
    if not subject:
        raise HTTPException(404,'Subject not found')
    teachers=(await db.scalars(select(Teacher).join(teacher_subjects,teacher_subjects.c.teacher_id==Teacher.id).where(Teacher.school_id==user.school_id,teacher_subjects.c.subject_id==subject_id).order_by(Teacher.full_name))).all()
    rows=(await db.execute(select(TimetableSlot.teacher_id,SchoolClass.name,Section.name).join(SchoolClass,SchoolClass.id==TimetableSlot.class_id).outerjoin(Section,Section.id==TimetableSlot.section_id).join(AcademicSession,AcademicSession.id==TimetableSlot.academic_session_id).where(TimetableSlot.school_id==user.school_id,TimetableSlot.subject_id==subject_id,AcademicSession.is_active.is_(True),AcademicSession.end_date>=date.today()))).all()
    return dict(code=subject.code,category=subject.category,teacher_count=len(teachers),teachers=[dict(id=t.employee_code,name=t.full_name,classes=sorted({f'{c} {s or "-"}' for tid,c,s in rows if tid==t.id})) for t in teachers])
