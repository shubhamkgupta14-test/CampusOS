import { chooseDropdown } from '../../components/ui/dropdownTest'
// @vitest-environment jsdom
vi.mock('../../core/permissions', async (original) => ({ ...await original<typeof import('../../core/permissions')>(), usePermissions: () => ({ role: mocks.role, canRead: () => true, canWrite: () => true }) }))
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { StudentDocuments } from './StudentDocuments'
import { StudentMarks } from './StudentMarks'
import { assessmentGroups, type AcademicRecord, type StudentProfile } from './studentProfile'

const mocks = vi.hoisted(() => ({ api: vi.fn(),role:'GLOBAL_ADMIN' }))
vi.mock('../../core/apiClient', () => ({ api: (...args: unknown[]) => mocks.api(...args) }))
const result = { id: 'score', enrollment_id: 'enrollment', subject_id: 'math', subject_name: 'Mathematics', assessment_name: 'Half-yearly', marks_obtained: '85', maximum_marks: '100', remarks: 'Good progress' }
const record: AcademicRecord = { id: 'enrollment', academic_session_id: 'session', session_name: '2026-27', start_date: '2026-07-01', end_date: '2027-06-30', is_active: true, class_id: 'five', class_name: '5', section_id: null, section_name: null, roll_no: 1, status: 'ACTIVE', remarks: 'Current remark', marks_obtained: '85', maximum_marks: '100', percentage: '85', results: [result] }
const student: StudentProfile = { id: 'student', admission_no: 'RDHS-S-26-0001-3', full_name: 'Synthetic Student', gender: null, dob: null, guardian_name: 'Guardian', guardian_phone: '9999999999', profile: { aadhaar: '000001000001' }, profile_complete: false, siblings: [], enrollments: [record] }
beforeEach(()=>{
 mocks.role='GLOBAL_ADMIN';mocks.api.mockReset()
 mocks.api.mockImplementation((path:string,init?:RequestInit)=>{if(path.startsWith('/school/uploaded-documents'))return Promise.resolve([]);
  if(path==='/school/setup/sessions')return Promise.resolve([{id:'session',name:'2026-27',is_active:true,end_date:'2099-06-30'}])
  if(init?.method==='POST'){
   const body=JSON.parse(init.body as string)
   return Promise.resolve({id:'doc',recipient_type:'STUDENT',certificate_type:body.certificate_type,certificate_no:'RDHS/CERT/2026-27/0001',recipient_name:student.full_name,recipient_code:student.admission_no,purpose:body.purpose,issued_at:'2026-12-28',snapshot_data:{school_name:'R D H S School',school_code:'RDHS',theme_color:'#059669',recipient_name:student.full_name,recipient_code:student.admission_no,guardian_name:student.guardian_name,guardian_phone:student.guardian_phone,class_name:'5',section_name:null,roll_no:1,session_name:'2026-27',issued_on:'2026-12-28',issued_by:'School Admin',assessment_name:body.assessment_name,results:[result],total_obtained:'85',total_maximum:'100',percentage:'85'}})
  }
  return Promise.resolve(path==='/school/setup/subjects'?[{id:'math',name:'Mathematics'}]:[])
 })
})
afterEach(()=>{cleanup();vi.restoreAllMocks()})
describe.each([['Student ID card','ID_CARD'],['Report card','REPORT_CARD'],['Bonafide certificate','BONAFIDE']])('printable %s',(label,kind)=>{
 it('issues through shared history and prints a frozen snapshot without Aadhaar',async()=>{
  const print=vi.spyOn(window,'print').mockImplementation(()=>undefined)
  render(<StudentDocuments student={student}/>)
  await screen.findByText('No documents issued yet.')
  fireEvent.click(within(screen.getByRole('heading',{name:label}).closest('section')!).getByRole('button',{name:'Generate'}))
  if(kind==='REPORT_CARD')chooseDropdown(within(screen.getByRole('dialog')).getByRole('combobox',{name:'Assessment / exam'}),'Half-yearly')
  if(kind==='BONAFIDE'){expect((screen.getByLabelText('Issue date') as HTMLInputElement).value).toBe(new Date().toLocaleDateString('en-CA'));fireEvent.change(screen.getByLabelText('Purpose (optional)'),{target:{value:'Scholarship'}});fireEvent.change(screen.getByLabelText('Issue date'),{target:{value:'2026-12-20'}})}
  const modal=screen.getByRole('dialog')
  fireEvent.submit(within(modal).getByRole('button',{name:'Generate document'}).closest('form')!)
  await screen.findByText('RDHS/CERT/2026-27/0001')
  const preview=screen.getByRole('dialog')
  expect(within(preview).getByRole('heading',{name:'R D H S School'})).toBeTruthy()
  expect(within(preview).queryByText('000001000001')).toBeNull()
  expect(preview.querySelector<HTMLElement>('.certificate-page')?.style.getPropertyValue('--certificate-color')).toBe('#059669')
  if(kind==='REPORT_CARD')expect(within(preview).getByText('85%')).toBeTruthy()
  const call=mocks.api.mock.calls.find(([path,init])=>path==='/school/certificates'&&init?.method==='POST')!
  expect(JSON.parse(call[1].body)).toMatchObject({certificate_type:kind,student_id:'student',academic_session_id:'session'})
  if(kind==='BONAFIDE')expect(JSON.parse(call[1].body)).toMatchObject({purpose:'Scholarship',issue_date:'2026-12-20'})
  fireEvent.click(within(preview).getByRole('button',{name:'Print / Save PDF'}))
  expect(print).toHaveBeenCalledOnce()
 })
})

it('groups results by session then assessment with only the current session expanded', async () => {
  const historical = { ...record, id: 'old-enrollment', session_name: '2025-26', is_active: false, results: [{ ...result, id: 'old-score', assessment_name: 'Annual examination' }] }
  render(<StudentMarks studentId="student" records={[record, historical]} onChanged={vi.fn()} />)
  expect(mocks.api.mock.calls.some(([path])=>path==='/school/setup/subjects')).toBe(false)
  const current = screen.getByRole('heading', { name: 'Session 2026-27' }).closest('details')!
  const old = screen.getByRole('heading', { name: 'Session 2025-26' }).closest('details')!
  expect(current.open).toBe(true)
  expect(old.open).toBe(false)
  expect(within(current).getByText('Half-yearly')).toBeTruthy()
  expect(assessmentGroups([result, { ...result, id: 'second', marks_obtained: '75' }])[0].obtained).toBe(160)
})

it.each([['GLOBAL_ADMIN',3],['OFFICE_CLERK',3],['ACADEMIC_CONTROLLER',3],['CLASS_TEACHER',1],['FEE_COLLECTOR',0],['VIEWER',0]])('gates Student document generation for %s',async(role,count)=>{
 mocks.role=role
 render(<StudentDocuments student={student}/>)
 await screen.findByText('No documents issued yet.')
 expect(screen.queryAllByRole('button',{name:'Generate'})).toHaveLength(Number(count))
 if(role==='CLASS_TEACHER')expect(within(screen.getByRole('heading',{name:'Report card'}).closest('section')!).getByRole('button',{name:'Generate'})).toBeTruthy()
 if(role==='ACADEMIC_CONTROLLER')expect(within(screen.getByRole('heading',{name:'Report card'}).closest('section')!).getByRole('button',{name:'Generate'})).toBeTruthy()
})
it('views and prints saved details instead of rebuilding from a promoted student',async()=>{
 const print=vi.spyOn(window,'print').mockImplementation(()=>undefined)
 const row={id:'frozen',recipient_type:'STUDENT',certificate_type:'BONAFIDE',certificate_no:'OLD-CERT',recipient_name:'Original Student',session_name:'2025-26',issued_at:'2026-06-01',issue_date:'2026-05-31',issued_by:'School Clerk',purpose:'Passport',details:'Passport'}
 mocks.api.mockImplementation((path:string)=>Promise.resolve(path.startsWith('/school/certificates?')?[row]:{...row,snapshot_data:{school_name:'Original School',school_code:'RDHS',student_name:'Original Student',guardian_name:'Guardian',admission_no:'OLD-ID',class_name:'5',section_name:'A',roll_no:1,session_name:'2025-26',issued_on:'2026-05-31',issued_by:'School Clerk',theme_color:'#059669'}}))
 render(<StudentDocuments student={{...student,enrollments:student.enrollments.map(r=>({...r,class_name:'6',section_name:'B',session_name:'2026-27'}))}}/>)
 const record=(await screen.findByText('OLD-CERT')).closest('tr')!
 expect(within(record).getByText('Passport')).toBeTruthy()
 expect(within(record).getByText('School Clerk')).toBeTruthy()
 fireEvent.click(within(record).getByRole('button',{name:'View'}))
 await screen.findByRole('heading',{name:'Original School'})
 expect(screen.getByText('Original Student')).toBeTruthy()
 expect(print).not.toHaveBeenCalled()
 fireEvent.click(within(screen.getByRole('dialog')).getByRole('button',{name:'Close'}))
 fireEvent.click(within(record).getByRole('button',{name:'Print'}))
 await waitFor(()=>expect(print).toHaveBeenCalledOnce())
 expect(mocks.api.mock.calls.filter(([path])=>path==='/school/certificates/frozen')).toHaveLength(2)
 expect(mocks.api.mock.calls.some(([,options])=>options?.method==='POST')).toBe(false)
})


it('searches Details / Purpose and filters generated history by session inline',async()=>{
 mocks.api.mockResolvedValue([{id:'one',certificate_type:'BONAFIDE',certificate_no:'CERT-1',purpose:'',details:'Scholarship application',session_name:'2026-27',issued_at:'2026-12-01'},{id:'two',certificate_type:'REPORT_CARD',certificate_no:'CERT-2',purpose:'',details:'Annual examination',session_name:'2025-26',issued_at:'2026-06-01'}])
 render(<StudentDocuments student={student}/>);await screen.findByText('CERT-1')
 expect(screen.getByRole('combobox',{name:'Session'})).toBeTruthy()
 fireEvent.change(screen.getByRole('textbox',{name:'Search records'}),{target:{value:'Scholarship'}})
 expect(screen.getByText('CERT-1')).toBeTruthy();expect(screen.queryByText('CERT-2')).toBeNull()
 expect(screen.getByRole('button',{name:'View'}).textContent).toBe('')
 expect(screen.getByRole('button',{name:'Print'}).textContent).toBe('')
})


it('provides Issue document inside the Student Documents tab with No Dues available to Global Admin',async()=>{
 render(<StudentDocuments student={student}/>);await screen.findByText('No documents issued yet.');fireEvent.click(screen.getByRole('button',{name:'Issue document'}));const dialog=screen.getByRole('dialog');await within(dialog).findByRole('combobox',{name:'Document type'});chooseDropdown(within(dialog).getByRole('combobox',{name:'Document type'}),'NO_DUES');expect(within(dialog).getByText(/All recorded sessions must/)).toBeTruthy()
})


it('opens pending-fee details instead of an error toast when No Dues is blocked',async()=>{
 const original=mocks.api.getMockImplementation()!,dispatch=vi.spyOn(window,'dispatchEvent')
 const detail={code:'NO_DUES_PENDING_FEES',message:'Pending fees',student_name:student.full_name,admission_no:student.admission_no,previous_due:'40.00',total_due:'45.00',selected_session_name:'2026-27',sessions:[{session_name:'2025-26',is_previous:true,total_due:'40.00',months:[{month_key:'2025-08',label:'Aug',due:'40.00'}],other:[]},{session_name:'2026-27',is_previous:false,total_due:'5.00',months:[{month_key:'2026-07',label:'Jul',due:'5.00'}],other:[]}]}
 mocks.api.mockImplementation((path:string,init?:RequestInit)=>init?.method==='POST'?Promise.reject(Object.assign(new Error('Pending fees'),{detail})):original(path,init))
 render(<StudentDocuments student={student}/>);await screen.findByText('No documents issued yet.');fireEvent.click(screen.getByRole('button',{name:'Issue document'}));let modal=screen.getByRole('dialog');await within(modal).findByRole('combobox',{name:'Document type'});chooseDropdown(within(modal).getByRole('combobox',{name:'Document type'}),'NO_DUES');fireEvent.submit(within(modal).getByRole('button',{name:'Issue document'}).closest('form')!)
 modal=await screen.findByRole('dialog',{name:'Pending fees'});expect(within(modal).getByText('Previous session dues')).toBeTruthy();expect(within(modal).getByText('Total pending')).toBeTruthy();expect(within(modal).getByText('Aug 2025')).toBeTruthy();expect(within(modal).getByText('Jul 2026')).toBeTruthy();expect(dispatch.mock.calls.some(([event])=>event.type==='campusos:toast')).toBe(false);expect(mocks.api.mock.calls.find(([,init])=>init?.method==='POST')?.[1].suppressToast).toBe(true)
 fireEvent.click(within(modal).getByRole('button',{name:'Close'}));expect(screen.queryByRole('dialog',{name:'Pending fees'})).toBeNull();expect(screen.getByRole('dialog',{name:'Issue document'})).toBeTruthy()
})
it('offers saved fee receipts inside Issue document and never submits a new receipt',async()=>{
 const original=mocks.api.getMockImplementation()!,print=vi.spyOn(window,'print').mockImplementation(()=>undefined)
 const receipt={id:'receipt-document',certificate_type:'FEE_RECEIPT',certificate_no:'R-001',issued_at:'2027-01-01',details:'Payment proof / 145.00'}
 mocks.api.mockImplementation((path:string,init?:RequestInit)=>path.includes('certificate_type=FEE_RECEIPT')?Promise.resolve([receipt]):path==='/school/certificates/receipt-document'?Promise.resolve({...receipt,recipient_type:'STUDENT',snapshot_data:{school_name:'Receipt School',school_code:'TEST',issued_on:'2027-01-01',issued_by:'Clerk',fee_receipt:{id:'payment',school_name:'Receipt School',school_code:'TEST',receipt_no:'R-001',paid_at:'2027-01-01',amount:'145',mode:'CASH',reference_no:null,admission_no:student.admission_no,student_name:student.full_name,session_name:'2026-27',class_name:'5',section_name:'A',lines:[]}}}):original(path,init))
 render(<StudentDocuments student={student}/>);await screen.findByText('No documents issued yet.');fireEvent.click(screen.getByRole('button',{name:'Issue document'}));const modal=screen.getByRole('dialog');await within(modal).findByRole('combobox',{name:'Document type'});chooseDropdown(within(modal).getByRole('combobox',{name:'Document type'}),'FEE_RECEIPT');await within(modal).findByText('R-001');expect(within(modal).queryByRole('button',{name:'Issue document'})).toBeNull();fireEvent.click(within(modal).getByRole('button',{name:'Print receipt'}));await screen.findByRole('heading',{name:'Receipt School'});await waitFor(()=>expect(print).toHaveBeenCalledOnce());expect(mocks.api.mock.calls.some(([,init])=>init?.method==='POST')).toBe(false)
})
