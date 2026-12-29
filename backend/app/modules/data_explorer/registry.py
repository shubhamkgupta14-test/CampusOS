"""Only explicitly listed fields can be searched, displayed or edited."""
from app.modules.admissions.models import Student, AdmissionApplication
from app.modules.enrollments.models import StudentEnrollment
from app.modules.users.models import Teacher
from app.modules.core_setup.models import SchoolClass, Section, Subject, AcademicSession
from app.modules.fees.models import FeeComponent, FeePayment
from app.modules.attendance.models import StudentAttendance
from app.modules.timetable.models import TimetableSlot


def entry(model, name, visible, editable=None, foreign=None):
    for key,definition in (editable or {}).items():
        length=getattr(model.__table__.columns[key].type,'length',None)
        if length and 'max_length' in definition:
            definition['max_length']=min(length,definition['max_length'])
    return dict(model=model, display_name=name, visible_columns=visible, searchable_columns=[c for c in visible if hasattr(model,c)], editable_columns=editable or {}, foreign=foreign or {})


EDITABLE_SCHEMA_REGISTRY = {
 'students':entry(Student,'Students',['admission_no','full_name','dob','gender','guardian_name','guardian_phone'],{'dob':{'type':'date','nullable':True},'gender':{'type':'enum','nullable':True,'options':['MALE','FEMALE','OTHER']},'full_name':{'type':'string','max_length':160},'guardian_name':{'type':'string','max_length':160},'guardian_phone':{'type':'string','max_length':30}}),
 'enrollments':entry(StudentEnrollment,'Enrollments',['student_id','academic_session_id','class_id','section_id','roll_no','status','remarks'],{'remarks':{'type':'string','max_length':1000}}, {'student_id':Student,'academic_session_id':AcademicSession,'class_id':SchoolClass,'section_id':Section}),
 'teachers':entry(Teacher,'Teachers',['employee_code','full_name','email','phone'],{'full_name':{'type':'string','max_length':160},'phone':{'type':'string','max_length':30}}),
 'admissions':entry(AdmissionApplication,'Admissions',['full_name','guardian_name','guardian_phone','status'],{'guardian_name':{'type':'string','max_length':160},'guardian_phone':{'type':'string','max_length':30}}),
 'classes':entry(SchoolClass,'Classes',['name','display_order'],{'name':{'type':'string','max_length':80}}),
 'sections':entry(Section,'Sections',['class_id','name'],{'name':{'type':'string','max_length':40}},{'class_id':SchoolClass}),
 'subjects':entry(Subject,'Subjects',['name','code'],{'name':{'type':'string','max_length':100},'code':{'type':'string','max_length':40}}),
 'sessions':entry(AcademicSession,'Sessions',['name','start_date','end_date','is_active'],{'name':{'type':'string','max_length':40},'start_date':{'type':'date'},'end_date':{'type':'date'}}),
 'fee_components':entry(FeeComponent,'Fee Components',['academic_session_id','class_id','name','kind','amount'],{'name':{'type':'string','max_length':100},'amount':{'type':'number','min':0.01}}, {'academic_session_id':AcademicSession,'class_id':SchoolClass}),
 'fee_payments':entry(FeePayment,'Fee Payments',['student_id','receipt_no','amount','mode','paid_at'],{}, {'student_id':Student}),
 'attendance':entry(StudentAttendance,'Attendance',['student_id','class_id','section_id','attendance_date','status'],{}, {'student_id':Student,'class_id':SchoolClass,'section_id':Section}),
 'timetable':entry(TimetableSlot,'Timetable',['class_id','section_id','subject_id','teacher_id','weekday','period_number','start_minute','end_minute'],{}, {'class_id':SchoolClass,'section_id':Section,'subject_id':Subject,'teacher_id':Teacher}),
}
