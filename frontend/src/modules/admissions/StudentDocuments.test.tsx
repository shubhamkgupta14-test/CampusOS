import { chooseDropdown } from '../../components/ui/dropdownTest'
// @vitest-environment jsdom
vi.mock('../../core/permissions', async (original) => ({ ...await original<typeof import('../../core/permissions')>(), usePermissions: () => ({ role: 'GLOBAL_ADMIN', canRead: () => true, canWrite: () => true }) }))
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { StudentDocuments } from './StudentDocuments'
import { StudentMarks } from './StudentMarks'
import { assessmentGroups, type AcademicRecord, type StudentProfile } from './studentProfile'

const mocks = vi.hoisted(() => ({ api: vi.fn() }))
vi.mock('../../core/apiClient', () => ({ api: (...args: unknown[]) => mocks.api(...args) }))
const result = { id: 'score', enrollment_id: 'enrollment', subject_id: 'math', subject_name: 'Mathematics', assessment_name: 'Half-yearly', marks_obtained: '85', maximum_marks: '100', remarks: 'Good progress' }
const record: AcademicRecord = { id: 'enrollment', academic_session_id: 'session', session_name: '2026-27', start_date: '2026-07-01', end_date: '2027-06-30', is_active: true, class_id: 'five', class_name: '5', section_id: null, section_name: null, roll_no: 1, status: 'ACTIVE', remarks: 'Current remark', marks_obtained: '85', maximum_marks: '100', percentage: '85', results: [result] }
const student: StudentProfile = { id: 'student', admission_no: 'RDHS-S-26-0001-3', full_name: 'Synthetic Student', gender: null, dob: null, guardian_name: 'Guardian', guardian_phone: '9999999999', profile: { aadhaar: '000001000001' }, profile_complete: false, siblings: [], enrollments: [record] }
beforeEach(()=>{
 mocks.api.mockReset()
 mocks.api.mockImplementation((path:string,init?:RequestInit)=>{
  if(path==='/school/setup/sessions')return Promise.resolve([{id:'session',name:'2026-27',is_active:true,end_date:'2099-06-30'}])
  if(init?.method==='POST'){
   const body=JSON.parse(init.body as string)
   return Promise.resolve({id:'doc',recipient_type:'STUDENT',certificate_type:body.certificate_type,certificate_no:'RDHS/CERT/2026-27/0001',recipient_name:student.full_name,recipient_code:student.admission_no,purpose:body.purpose,issued_at:'2026-12-28',snapshot_data:{school_name:'R D H S School',school_code:'RDHS',theme_color:'#059669',recipient_name:student.full_name,recipient_code:student.admission_no,guardian_name:student.guardian_name,guardian_phone:student.guardian_phone,class_name:'5',section_name:null,roll_no:1,session_name:'2026-27',issued_on:'2026-12-28',issued_by:'School Admin',assessment_name:body.assessment_name,results:[result],total_obtained:'85',total_maximum:'100',percentage:'85'}})
  }
  return Promise.resolve(path==='/school/setup/subjects'?[{id:'math',name:'Mathematics'}]:[])
 })
})
afterEach(()=>{cleanup();vi.restoreAllMocks()})
describe.each([['ID card','ID_CARD'],['Report card','REPORT_CARD'],['Bonafide certificate','BONAFIDE']])('printable %s',(label,kind)=>{
 it('issues through shared history and prints a frozen snapshot without Aadhaar',async()=>{
  const print=vi.spyOn(window,'print').mockImplementation(()=>undefined)
  render(<StudentDocuments student={student}/>)
  await screen.findByText('No documents issued yet.')
  fireEvent.click(screen.getByRole('button',{name:'Issue document'}))
  chooseDropdown(await within(screen.getByRole('dialog')).findByRole('combobox',{name:'Document type'}),kind)
  if(kind==='REPORT_CARD')chooseDropdown(screen.getByRole('combobox',{name:'Assessment'}),'Half-yearly')
  const modal=screen.getByRole('dialog')
  fireEvent.submit(within(modal).getByRole('button',{name:'Issue document'}).closest('form')!)
  await screen.findByText('RDHS/CERT/2026-27/0001')
  const preview=screen.getByRole('dialog')
  expect(within(preview).getByRole('heading',{name:'R D H S School'})).toBeTruthy()
  expect(within(preview).queryByText('000001000001')).toBeNull()
  expect(preview.querySelector<HTMLElement>('.certificate-page')?.style.getPropertyValue('--certificate-color')).toBe('#059669')
  if(kind==='REPORT_CARD')expect(within(preview).getByText('85%')).toBeTruthy()
  const call=mocks.api.mock.calls.find(([path,init])=>path==='/school/certificates'&&init?.method==='POST')!
  expect(JSON.parse(call[1].body)).toMatchObject({certificate_type:kind,student_id:'student',academic_session_id:'session'})
  fireEvent.click(within(preview).getByRole('button',{name:'Print / Save PDF'}))
  expect(print).toHaveBeenCalledOnce()
 })
})

it('groups results by session then assessment with only the current session expanded', async () => {
  const historical = { ...record, id: 'old-enrollment', session_name: '2025-26', is_active: false, results: [{ ...result, id: 'old-score', assessment_name: 'Annual examination' }] }
  render(<StudentMarks studentId="student" records={[record, historical]} onChanged={vi.fn()} />)
  await waitFor(() => expect(mocks.api).toHaveBeenCalledWith('/school/setup/subjects'))
  const current = screen.getByRole('heading', { name: 'Session 2026-27' }).closest('details')!
  const old = screen.getByRole('heading', { name: 'Session 2025-26' }).closest('details')!
  expect(current.open).toBe(true)
  expect(old.open).toBe(false)
  expect(within(current).getByText('Half-yearly')).toBeTruthy()
  expect(assessmentGroups([result, { ...result, id: 'second', marks_obtained: '75' }])[0].obtained).toBe(160)
})
