"""Independent API acceptance matrix for the Basic staff verifier."""
ALL = {'GLOBAL_ADMIN','CLASS_TEACHER','OFFICE_CLERK','FEE_COLLECTOR','ACADEMIC_CONTROLLER','VIEWER'}
ADMIN = {'GLOBAL_ADMIN'}
ACADEMIC = ADMIN | {'ACADEMIC_CONTROLLER'}
OFFICE = ADMIN | {'OFFICE_CLERK'}
FEES = ADMIN | {'FEE_COLLECTOR','VIEWER'}
READ_CASES = [
    ('/school/events', ALL),
    ('/school/certificates',OFFICE|{'ACADEMIC_CONTROLLER','VIEWER'}),
    ('/school/dashboard', ALL), ('/school/branding', ALL), ('/school/lookups', ALL),
    ('/school/settings', ADMIN), ('/users', ADMIN),
    ('/school/setup/sessions', ALL), ('/school/setup/classes', ALL), ('/school/setup/sections', ALL),
    ('/school/setup/sessions/{session}/details', ALL), ('/school/setup/classes/{class}/details', ALL),
    ('/school/setup/subjects', ALL-{'FEE_COLLECTOR'}),
    ('/school/setup/classes/overview', ALL),
    ('/school/setup/subjects/{subject}/details', ALL-{'FEE_COLLECTOR'}),
    ('/school/students', ALL),
    ('/school/students/{student}', ALL),
    ('/school/teachers', OFFICE|{'ACADEMIC_CONTROLLER','VIEWER'}),
    ('/school/teachers/{teacher}', OFFICE|{'ACADEMIC_CONTROLLER','VIEWER'}),
    ('/school/admissions', OFFICE|{'VIEWER'}),
    ('/school/attendance', ACADEMIC|{'CLASS_TEACHER','VIEWER'}),
    ('/school/timetable', ACADEMIC|{'CLASS_TEACHER','VIEWER'}),
    ('/school/timetable/plans', ACADEMIC|{'CLASS_TEACHER','VIEWER'}),
    ('/school/enrollments/roster', ACADEMIC),
    ('/school/fees/components', FEES), ('/school/fees/register', FEES), ('/school/fees/lookup', FEES),
    ('/school/students/{student}/documents', OFFICE|{'ACADEMIC_CONTROLLER','VIEWER'}),
    ('/school/teachers/{teacher}/documents', OFFICE|{'ACADEMIC_CONTROLLER','VIEWER'}),
]
WRITE_CASES = [
    ('POST','/school/certificates',ADMIN|{'OFFICE_CLERK','ACADEMIC_CONTROLLER'}), ('PUT','/school/setup/classes/{class}/subjects',ACADEMIC),
    ('POST','/school/events',ACADEMIC), ('PUT','/school/events/{subject}',ACADEMIC), ('DELETE','/school/events/{subject}',ACADEMIC),
    ('PATCH','/profile',ADMIN),
    ('PATCH','/school/settings',ADMIN), ('PATCH','/school/theme',ADMIN),
    ('POST','/users',ADMIN), ('PUT','/users/{admin}',ADMIN),
    ('POST','/school/setup/sessions',ACADEMIC), ('POST','/school/setup/sessions/{session}/activate',ACADEMIC),
    ('POST','/school/setup/classes',ACADEMIC), ('POST','/school/setup/sections',ACADEMIC), ('POST','/school/setup/subjects',ACADEMIC),
    ('DELETE','/school/setup/subjects/{subject}',ACADEMIC),
    ('POST','/school/admissions',OFFICE), ('PATCH','/school/admissions/{student}',OFFICE), ('POST','/school/admissions/{student}/enroll',OFFICE),
    ('POST','/school/students',ADMIN), ('PUT','/school/students/{student}',ADMIN), ('DELETE','/school/students/{student}',ADMIN),
    ('PATCH','/school/students/{student}/profile',OFFICE), ('PATCH','/school/students/{student}/enrollments/{enrollment}/remarks',ACADEMIC),
    ('POST','/school/students/{student}/results',ACADEMIC), ('PUT','/school/students/{student}/results/{subject}',ACADEMIC), ('DELETE','/school/students/{student}/results/{subject}',ACADEMIC),
    ('POST','/school/teachers',OFFICE), ('PUT','/school/teachers/{teacher}',OFFICE), ('DELETE','/school/teachers/{teacher}',ADMIN),
    ('POST','/school/attendance',ADMIN|{'CLASS_TEACHER'}),
    ('POST','/school/timetable/generate-school',ACADEMIC), ('POST','/school/timetable/generate',ACADEMIC), ('PUT','/school/timetable/cell',ACADEMIC), ('PUT','/school/timetable/cell/swap',ACADEMIC),
    ('POST','/school/enrollments/promote',ACADEMIC), ('POST','/school/enrollments/rearrange-rolls',ACADEMIC), ('POST','/school/enrollments/monitor',ACADEMIC),
    ('POST','/school/fees/components',ADMIN), ('PUT','/school/fees/components/{subject}',ADMIN), ('DELETE','/school/fees/components/{subject}',ADMIN),
    ('POST','/school/fees/payments',ADMIN|{'FEE_COLLECTOR'}), ('POST','/school/fees/preview',ADMIN|{'FEE_COLLECTOR'}),
    ('POST','/school/students/{student}/documents',ADMIN|{'OFFICE_CLERK','ACADEMIC_CONTROLLER'}), ('POST','/school/teachers/{teacher}/documents',ADMIN),
]
