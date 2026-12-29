"""Transaction-local audit summaries; never capture request bodies or sensitive fields."""
from sqlalchemy import event, inspect
from sqlalchemy.orm import Session
from app.modules.audit.models import AuditLog

MODULES = {'students':'Students', 'student_enrollments':'Enrollments', 'admission_applications':'Admissions', 'teachers':'Teachers', 'classes':'Classes', 'sections':'Classes', 'subjects':'Subjects', 'academic_sessions':'Sessions', 'fee_components':'Fees', 'fee_payments':'Fees', 'student_attendance':'Attendance', 'teacher_attendance':'Attendance', 'timetable_slots':'Timetable', 'timetable_plans':'Timetable', 'users':'Users', 'schools':'Settings', 'school_events':'Events'}


def audit(db, user, module, action, summary, school_code='Platform'):
    db.add(AuditLog(school_id=user.school_id, school_code=school_code, actor=user.full_name or user.email, role=user.role, module=module, action=action, summary=' '.join(summary.split())[:500]))


@event.listens_for(Session, 'before_flush')
def record_changes(session, context, instances):
    actor = session.info.get('audit_actor')
    if not actor:
        return
    from app.modules.root.models import School
    from app.modules.admissions.models import Student
    from app.modules.core_setup.models import SchoolClass, Section, AcademicSession
    attendance = {}
    for item in list(session.new) + list(session.dirty) + list(session.deleted):
        table = getattr(item, '__tablename__', '')
        if table not in MODULES or (item in session.dirty and not session.is_modified(item, include_collections=True)):
            continue
        school_id = getattr(item, 'id', None) if table == 'schools' else getattr(item, 'school_id', None)
        school = item if table == 'schools' else session.get(School, school_id) if school_id else None
        code = school.school_code if school else 'Platform'
        action = 'DELETE' if item in session.deleted else 'CREATE' if item in session.new else 'UPDATE'
        label = next((str(getattr(item, key)) for key in ['full_name','name','title','employee_code'] if getattr(item, key, None)), MODULES[table].lower())
        verb = {'CREATE':'Created','UPDATE':'Updated','DELETE':'Deleted'}[action]
        entity = {'students':'student','teachers':'teacher','classes':'class','sections':'section','subjects':'subject','academic_sessions':'session','fee_components':'fee component','schools':'school','school_events':'event'}.get(table, MODULES[table].lower())
        summary = f'{verb} {entity} {label}'
        if table in {'student_attendance','teacher_attendance'}:
            if item in session.deleted:
                continue
            key = (school_id, code, getattr(item, 'class_id', None), getattr(item, 'section_id', None), item.attendance_date, table)
            counts = attendance.setdefault(key, {})
            status = getattr(item.status, 'value', item.status)
            counts[status] = counts.get(status, 0) + 1
            continue
        if table == 'fee_payments':
            student = session.get(Student, item.student_id)
            action = 'COLLECT'
            summary = f'Collected \u20b9{item.amount} ({item.mode.replace("_", " ").title()}) for {student.full_name if student else "student"} — Receipt #{item.receipt_no}'
        elif table == 'student_enrollments':
            student = session.get(Student, item.student_id)
            school_class = session.get(SchoolClass, item.class_id)
            action = 'ENROLL' if item in session.new else 'UPDATE'
            section=session.get(Section,item.section_id) if item.section_id else None
            academic_session=session.get(AcademicSession,item.academic_session_id)
            summary = f'{"Enrolled" if action == "ENROLL" else "Updated enrollment for"} {student.full_name if student else "student"} in Class {school_class.name if school_class else "unassigned"}/{section.name if section else "-"} ({academic_session.name if academic_session else "session"})'
        elif table == 'users':
            role = next((r.name for r in item.roles), 'staff')
            summary = f'{verb} {role} account for {item.email}'
            if item in session.dirty and inspect(item).attrs.is_active.history.has_changes():
                summary = f'{"Reactivated" if item.is_active else "Deactivated"} {role} account for {item.email}'
        elif table == 'schools' and item in session.dirty and inspect(item).attrs.status.history.has_changes():
            action = 'STATUS_CHANGE'
            summary = f'Changed school {item.name} ({item.school_code}) to {getattr(item.status,"value",item.status).title()}'
        elif table == 'schools' and item in session.dirty and inspect(item).attrs.theme_config.history.has_changes():
            summary = f'Updated school theme to {item.theme_config.get("preset", "custom").replace("_", " ").title()}'
        elif table == 'admission_applications' and item in session.dirty and inspect(item).attrs.status.history.has_changes():
            action = 'STATUS_CHANGE'
            summary = f'Changed admission for {item.full_name} to {item.status}'
        if item in session.dirty and table not in {'users','schools','admission_applications','student_enrollments'}:
            changed = [a.key.replace('_',' ') for a in inspect(item).attrs if a.history.has_changes() and a.key not in {'password_hash','profile_data','mfa_secret','mfa_recovery_codes'} and not a.key.endswith('_id')]
            if changed:
                summary += ': ' + ', '.join(changed)
        session.add(AuditLog(school_id=school_id, school_code=code, actor=actor.full_name or actor.email, role=actor.role, module=MODULES[table], action=action, summary=' '.join(summary.split())[:500]))
    for (sid, code, cid, secid, day, table), counts in attendance.items():
        school_class = session.get(SchoolClass, cid) if cid else None
        section = session.get(Section, secid) if secid else None
        target = f'Class {school_class.name}/{section.name if section else "-"}' if school_class else 'teachers'
        detail = ', '.join(f'{value} {status.title()}' for status,value in counts.items())
        session.add(AuditLog(school_id=sid, school_code=code, actor=actor.full_name or actor.email, role=actor.role, module='Attendance', action='UPDATE', summary=f'Marked attendance for {target} on {day} ({detail})'[:500]))
