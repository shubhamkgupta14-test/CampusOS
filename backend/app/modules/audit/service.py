"""Transaction-local audit summaries; never capture request bodies or sensitive fields."""
from sqlalchemy import event, inspect
from sqlalchemy.orm import Session
from app.modules.audit.models import AuditLog

MODULES = {'students':'Students', 'student_enrollments':'Enrollments', 'admission_applications':'Admissions', 'teachers':'Teachers', 'classes':'Classes', 'sections':'Classes', 'subjects':'Subjects', 'academic_sessions':'Sessions', 'fee_components':'Fees', 'fee_payments':'Fees', 'student_attendance':'Attendance', 'teacher_attendance':'Attendance', 'timetable_slots':'Timetable', 'timetable_plans':'Timetable', 'users':'Users', 'schools':'Settings', 'school_events':'Events'}


# Only scalar business fields may enter detail snapshots. IDs, credentials,
# Aadhaar and free-form profile/request payloads never enter this allowlist.
AUDIT_FIELDS = {'name', 'full_name', 'title', 'code', 'school_code', 'employee_code',
                'admission_no', 'email', 'status', 'is_active', 'start_date',
                'end_date', 'attendance_date', 'amount', 'mode', 'kind',
                'roll_no', 'period_number', 'weekday', 'start_time', 'end_time',
                'location', 'is_holiday', 'gender', 'bundle_code'}


def safe_changes(item, action, session=None):
    from datetime import date, time
    from decimal import Decimal
    from enum import Enum
    old, new = {}, {}
    def clean(value):
        if isinstance(value, Enum):
            return value.value
        if isinstance(value, (date, time, Decimal)):
            return str(value)
        return value if isinstance(value, (str, int, float, bool, type(None))) else None
    state = inspect(item)
    for key in AUDIT_FIELDS.intersection(state.mapper.column_attrs.keys()):
        history = state.attrs[key].history
        if action == 'UPDATE' and not history.has_changes():
            continue
        label = key.replace('_', ' ').capitalize()
        if action != 'CREATE':
            old[label] = clean(history.deleted[0] if history.deleted else getattr(item, key, None) if action == 'DELETE' else None)
        if action != 'DELETE':
            new[label] = clean(getattr(item, key, None))
    for attribute, keys in {
        'profile_data': {'address','blood_group','designation','employment_type',
                         'qualifications','specialization','emergency_contact_name',
                         'emergency_contact_phone','father_name','mother_name'},
        'theme_config': {'preset','primary','accent','sidebar','primary_color','accent_color','sidebar_bg','address','affiliation_no'},
    }.items():
        if attribute not in state.mapper.column_attrs:
            continue
        history = state.attrs[attribute].history
        if action == 'UPDATE' and not history.has_changes():
            continue
        previous = history.deleted[0] if history.deleted and isinstance(history.deleted[0],dict) else {}
        current = getattr(item,attribute,None) or {}
        for key in keys:
            if action == 'UPDATE' and previous.get(key) == current.get(key):
                continue
            if key not in previous and key not in current:
                continue
            label = ('Theme ' if attribute == 'theme_config' else '') + key.replace('_',' ').capitalize()
            if action != 'CREATE':
                old[label] = clean(previous.get(key) if action != 'DELETE' else current.get(key))
            if action != 'DELETE':
                new[label] = clean(current.get(key))
    if session is not None:
        from app.modules.core_setup.models import SchoolClass, Section, AcademicSession, Subject
        from app.modules.admissions.models import Student
        from app.modules.users.models import Teacher
        for key, model in {'class_id': SchoolClass, 'target_class_id': SchoolClass,
                           'assigned_class_id': SchoolClass, 'section_id': Section,
                           'assigned_section_id': Section, 'academic_session_id': AcademicSession,
                           'student_id': Student, 'subject_id': Subject, 'teacher_id': Teacher}.items():
            if key not in state.mapper.column_attrs:
                continue
            history = state.attrs[key].history
            if action == 'UPDATE' and not history.has_changes():
                continue
            def display(value):
                row = session.get(model, value) if value else None
                return next((getattr(row, label) for label in ('full_name', 'name') if getattr(row, label, None)), None)
            label = key.removesuffix('_id').replace('_', ' ').capitalize()
            if action != 'CREATE':
                old[label] = display(history.deleted[0] if history.deleted else getattr(item, key, None) if action == 'DELETE' else None)
            if action != 'DELETE':
                new[label] = display(getattr(item, key, None))
    return {'old': old, 'new': new}


def audit(db, user, module, action, summary, school_code='Platform', changes=None):
    db.add(AuditLog(school_id=user.school_id, school_code=school_code, actor=user.full_name or user.email, role=user.role, module=module, action=action, summary=' '.join(summary.split())[:500], changes=changes or {'old': {}, 'new': {'Activity': ' '.join(summary.split())[:500]}}))


@event.listens_for(Session, 'before_flush')
def record_changes(session, context, instances):
    if session.info.get('bulk_migration'):
        return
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
        changes = safe_changes(item, action, session) if table not in {'student_attendance','teacher_attendance'} else {}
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
            if getattr(item,'discount_amount',0):
                summary += f' / Discount {item.discount_amount}: {item.discount_reason}'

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
            history=inspect(item).attrs.theme_config.history
            previous=history.deleted[0] if history.deleted else {}
            theme_changed=any((previous or {}).get(key)!=(item.theme_config or {}).get(key) for key in ['preset','primary','accent','sidebar'])
            summary=f'Updated school theme to {item.theme_config.get("preset", "custom").replace("_", " ").title()}' if theme_changed else 'Updated school document address or affiliation details'
        elif table == 'admission_applications' and item in session.dirty and inspect(item).attrs.status.history.has_changes():
            action = 'STATUS_CHANGE'
            summary = f'Changed admission for {item.full_name} to {item.status}'
        if item in session.dirty and table not in {'users','schools','admission_applications','student_enrollments'}:
            changed = [a.key.replace('_',' ') for a in inspect(item).attrs if a.history.has_changes() and a.key not in {'password_hash','profile_data','mfa_secret','mfa_recovery_codes'} and not a.key.endswith('_id')]
            if changed:
                summary += ': ' + ', '.join(changed)
        session.add(AuditLog(school_id=school_id, school_code=code, actor=actor.full_name or actor.email, role=actor.role, module=MODULES[table], action=action, changes=changes, summary=' '.join(summary.split())[:500]))
    for (sid, code, cid, secid, day, table), counts in attendance.items():
        school_class = session.get(SchoolClass, cid) if cid else None
        section = session.get(Section, secid) if secid else None
        target = f'Class {school_class.name}/{section.name if section else "-"}' if school_class else 'teachers'
        detail = ', '.join(f'{value} {status.title()}' for status,value in counts.items())
        session.add(AuditLog(school_id=sid, school_code=code, actor=actor.full_name or actor.email, role=actor.role, module='Attendance', action='UPDATE', changes={'old':session.info.get('audit_attendance_previous',{}).get((sid,cid,secid,day),{}),'new':counts}, summary=(f'Marked attendance for {target} on {day} ({detail})' + (f"; reason: {session.info.get('audit_attendance_reason')}" if session.info.get('audit_attendance_reason') else ''))[:500]))

    session.info.pop('audit_attendance_previous', None)
    session.info.pop('audit_attendance_reason', None)
