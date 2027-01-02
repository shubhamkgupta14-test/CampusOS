export function installFixtures(){
 const role=new URLSearchParams(location.search).get('qa_role')||'GLOBAL_ADMIN',today=new Date().toLocaleDateString('en-CA')
 const session={id:'session',name:'2026-27',start_date:'2026-07-01',end_date:'2099-06-30',is_active:true},classes=[{id:'five',name:'5'},{id:'six',name:'6'}],sections=[{id:'a',class_id:'five',name:'A'},{id:'b',class_id:'six',name:'B'}],subjects=[{id:'math',name:'Mathematics',code:'MATH'},{id:'science',name:'Science',code:'SCI'}]
 const school={id:'school',school_code:'RDHS',name:'R D H S School',bundle_code:'BASIC',status:'ACTIVE',active_session_name:session.name,module_codes:['CORE_SETUP','CERTIFICATES','FEES_BASIC'],theme_config:{preset:'emerald',board_type:'CBSE',affiliation_no:'1234567'},admin_email:'admin@rdhs.com',invitation_status:'ACCEPTED',created_at:'2026-07-01T12:00:00Z'}
 const user={id:'account',role,school_id:role==='ROOT'?null:'school',email:'staff@rdhs.com',full_name:'Responsive Test User',mfa_enabled:true,mfa_skipped:false}
 const result={id:'result',enrollment_id:'enrollment',subject_id:'math',subject_name:'Mathematics',assessment_name:'Half-yearly',marks_obtained:'85',maximum_marks:'100',remarks:'Good progress'}
 const enrollment={id:'enrollment',academic_session_id:'session',session_name:session.name,start_date:session.start_date,end_date:session.end_date,is_active:true,class_id:'five',class_name:'5',section_id:'a',section_name:'A',roll_no:1,status:'ACTIVE',remarks:'',results:[result],marks_obtained:'85',maximum_marks:'100',percentage:'85'}
 const student={id:'student',enrollment_id:'enrollment',admission_no:'RDHS-S-26-0001-3',full_name:'Aarav Responsive Test',gender:'MALE',dob:'2014-01-01',guardian_name:'Parent Responsive Test',guardian_phone:'9998887776',academic_session_id:'session',class_id:'five',section_id:'a',roll_no:1,status:'ACTIVE',display_status:'ACTIVE'}
 const studentProfile={...student,profile:{aadhaar:'123456789012',father_name:'Father Responsive Test',father_aadhaar:'234567890123',mother_name:'Mother Responsive Test',mother_aadhaar:null,address:'Test school residence, Main Road',blood_group:'AB+',emergency_contact_name:'Parent Responsive Test',emergency_contact_phone:'9998887776',previous_schools:[]},profile_complete:true,enrollments:[enrollment],siblings:[]}
 const teacher={id:'teacher',employee_code:'RDHS-T-26-0001-3',full_name:'Teacher Responsive Test',email:'teacher@rdhs.com',phone:'9998887775',subject_ids:['math','science'],eligible_class_ids:['five'],eligible_class_sections:[{class_id:'five',section_id:'a'}],assigned_class_id:'five',assigned_section_id:'a'}
 const profile={aadhaar:'333344445555',dob:'1990-01-01',gender:'FEMALE',joining_date:'2026-07-01',designation:'Subject Teacher',qualifications:'B.Ed.',specialization:'Science',address:'Test residence',blood_group:'A+',emergency_contact_name:'Emergency contact',emergency_contact_phone:'9998887775',experience:[]}
 const components=[{id:'tuition',academic_session_id:'session',class_id:'five',name:'Tuition',kind:'MONTHLY',amount:'150',locked:false},{id:'exam',academic_session_id:'session',class_id:'five',name:'Exam',kind:'OTHER',amount:'50',locked:false}]
 const ledger={enrollment_id:'enrollment',student_id:'student',admission_no:student.admission_no,name:student.full_name,academic_session_id:'session',session_name:session.name,class_id:'five',class_name:'5',section_id:'a',section_name:'A',previous_due:'0',session_fees:'1850',total_collected:'450',total_discount:'0',session_due:'1400',due:'1400',configured:true,monthly_component_id:'tuition',monthly_amount:'150',months:Array.from({length:12},(_,index)=>({key:`${index<6?2026:2027}-${String((index+6)%12+1).padStart(2,'0')}`,label:['Jul','Aug','Sep','Oct','Nov','Dec','Jan','Feb','Mar','Apr','May','Jun'][index],charge:'150',paid:index<3?'150':'0',due:index<3?'0':'150'})),other:[{id:'exam',name:'Exam',charge:'50',paid:'0',due:'50'}]}
 const plan={class_id:'five',section_id:'a',weekdays:[0,1,2,3,4],periods_per_day:2,start_minute:540,period_duration:40,schedule_mode:'DAILY',lunch_after_period:1,lunch_duration:30}
 const slots=[0,1,2,3,4].flatMap(weekday=>[1,2].map(period=>({id:`slot-${weekday}-${period}`,class_id:'five',section_id:'a',class_name:'5',section_name:'A',teacher_id:'teacher',teacher_name:teacher.full_name,subject_id:period===1?'math':'science',subject_name:period===1?'Mathematics':'Science',weekday,period_number:period,start_minute:period===1?540:610,end_minute:period===1?580:650})))
 const dashboard={today,role,active_session:{id:'session',name:session.name},counts:{students:25,teachers:8,classes:6,sections:12,subjects:10,admissions:5},setup:[true,true,true,true,true],fees_enabled:true,fees:{monthly:{collected:'15000',due:'4000'},annual:{collected:'125000',due:'27000'}},attendance:{PRESENT:20,ABSENT:2,LATE:1,HALFDAY:1,UNMARKED:1},teacher_attendance:{PRESENT:6,ABSENT:1,UNMARKED:1},events:[{date:today,title:'Annual sports day'}],top_students:[{id:'student',name:student.full_name,class_name:'5',percentage:85}],today_collected:'3500',recent_absent_count:3,admission_counts:{PENDING:3,APPROVED:2,FINAL_ENROLLED:25},recent_admissions:[{id:'admission',name:student.full_name,status:'PENDING'}],groups:[{class_id:'five',class_name:'5',section_id:'a',section_name:'A'}]}
 const json=value=>new Response(JSON.stringify(value),{status:200,headers:{'Content-Type':'application/json'}})
 window.fetch=async(input,options={})=>{
  const url=new URL(typeof input==='string'?input:input.url,location.href),path=url.pathname.replace(/^\/api\/v1/,'')
  if(path==='/migration/validate'){const invalid=new URLSearchParams(location.search).get('qa_import')==='errors';return json({summary:{classes:1,subjects:1,teachers:1,students:2},valid_by_entity:{classes:1,subjects:1,teachers:1,students:invalid?1:2},valid_count:invalid?4:5,invalid_count:invalid?1:0,error_count:invalid?1:0,errors:invalid?[{sheet:'Students & Dues',row:3,field:'opening_balance',message:'Enter a nonnegative opening balance with no more than two decimal places.'}]:[],validation_key:'synthetic-validation'})}
  if(path==='/migration/commit')return json({imported:{classes:1,sections:1,subjects:1,teachers:1,students:2,enrollments:2},opening_total:'2500.00',skipped:0,session_name:session.name,replayed:false})
  if(path==='/auth/me')return role==='LOGIN'?new Response('{}',{status:401}):json(user)
  if(path==='/config/public')return json({app_env:'production',dev_auto_prefill_password:false,dev_fixed_password:'',show_root_login_link:false})
  if(path.startsWith('/root/schools'))return json([school])
  if(path==='/school/settings'||path==='/school/branding')return json(school)
  if(path==='/school/dashboard')return json(dashboard)
  if(path==='/school/lookups')return json({classes,sections,subjects,class_teachers:[teacher]})
  if(path==='/school/setup/sessions')return json([session,{...session,id:'next',name:'2027-28',start_date:'2099-07-01',end_date:'2100-06-30',is_active:false}])
  if(path==='/school/setup/classes')return json(classes)
  if(path==='/school/setup/classes/overview')return json([{id:'class-a',class_id:'five',section_id:'a',name:'5',section:'A',subject_count:2,class_teacher:teacher.full_name,monitor:student.full_name,student_count:25}])
  if(path.endsWith('/assignment-options'))return json({teachers:[{id:'teacher',name:teacher.full_name}],students:[{id:'enrollment',name:student.full_name}]})
  if(path==='/school/setup/classes/subject-assignments')return json(classes.map(c=>({class_id:c.id,subject_ids:['math','science']})))
  if(path.startsWith('/school/setup/classes/')&&path.endsWith('/details'))return json({class_teacher_id:'teacher',class_teacher:teacher.full_name,monitor:student.full_name,subjects,students:25,teachers:[],timetable_assignments:[{id:'teaching',subject:'Mathematics',teacher:teacher.full_name,days:{'1':[1,2],'2':[1],'3':[2],'4':[1],'5':[2]}}]})
  if(path.startsWith('/school/setup/sessions/')&&path.endsWith('/details'))return json({admissions:25,students:25,teachers:8,classes:6})
  if(path==='/school/setup/sections')return json(sections)
  if(path==='/school/setup/subjects')return json(subjects.map(subject=>({...subject,teacher_count:1})))
  if(path.startsWith('/school/setup/subjects/')&&path.endsWith('/details'))return json({code:'MATH',teacher_count:1,teachers:[{id:teacher.employee_code,name:teacher.full_name,classes:['5 A']}]})
  if(path==='/school/students')return json([student])
  if(path.endsWith('/results/entry'))return json({subjects})
  if(path.startsWith('/school/students/')&&path.endsWith('/attendance'))return json([{date:today,status:'PRESENT'}])
  if(path.startsWith('/school/students/'))return json(studentProfile)
  if(path==='/school/teachers')return json([teacher])
  if(path.startsWith('/school/teachers/'))return json({...teacher,profile,schedule:slots.map(slot=>({...slot,session_name:session.name}))})
  if(path==='/school/admissions')return json([{id:'admission',student_name:student.full_name,target_class_id:'five',guardian_name:student.guardian_name,guardian_phone:student.guardian_phone,status:'PENDING',student_id:null}])
  if(path==='/school/fees/components')return json(components)
  if(path==='/school/fees/register')return json([ledger])
  if(path.startsWith('/school/fees/students/')||path==='/school/fees/lookup')return json({student_id:'student',admission_no:student.admission_no,name:student.full_name,history:[ledger],payments:[]})
  if(path==='/school/events')return json([{id:'event',title:'Annual sports day',description:'School sports and activities',start_date:today,end_date:today,is_holiday:false,location:'School ground'}])
  if(path==='/school/attendance/teachers')return json({teachers:[teacher],records:[]})
  if(path==='/school/attendance'||path==='/school/attendance/month')return json([])
  if(path==='/school/timetable/available-teachers')return json({current_teacher_id:'teacher',current_slot_id:slots[0].id,applies_to_days:[0,1,2,3,4],teachers:[{id:'teacher',name:teacher.full_name,status:'CURRENT',can_assign:true,can_swap:false,reason:'',assignments:slots.filter(slot=>slot.period_number===1)}]})
  if(path==='/school/timetable/plans')return json([plan])
  if(path==='/school/timetable')return json(slots)
  if(path==='/school/enrollments/roster')return json([{...student,id:'enrollment',processed_action:null}])
  if(path==='/school/certificates'||path==='/school/uploaded-documents')return json([])
  if(path==='/audit-logs')return json({rows:[],total:0})
  if(path==='/data-explorer/schema')return json([{key:'students',display_name:'Students',visible_columns:[{key:'name',label:'Name'}],editable_columns:{}}])
  if(path.startsWith('/data-explorer/'))return json({rows:[],total:0})
  if(path==='/users')return json({users:[],slots:['CLASS_TEACHER','OFFICE_CLERK','ACADEMIC_CONTROLLER','FEE_COLLECTOR','VIEWER'].map(role=>({role,used:0,limit:1}))})
  if(path==='/profile')return json(user)
  if(path.startsWith('/profile/mfa'))return json({enabled:true,skipped:false})
  return json([])
 }
}
