import { chooseDropdown } from '../../components/ui/dropdownTest'
// @vitest-environment jsdom
vi.mock('../../core/permissions', async (original) => ({ ...await original<typeof import('../../core/permissions')>(), usePermissions: () => ({ role: 'GLOBAL_ADMIN', canRead: () => true, canWrite: () => true }) }))
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { TeachersPage } from './TeachersPage'
import { TeacherProfilePage } from './TeacherProfilePage'
import { TeacherForm } from './TeacherForm'
import type { TeacherDetails } from './teacherProfile'

const mocks = vi.hoisted(() => ({ api: vi.fn() }))
vi.mock('../../core/apiClient', () => ({ api: (...args: unknown[]) => mocks.api(...args) }))
const classes = [{ id: 'five', name: '5' }, { id: 'six', name: '6' }]
const subjects = [{ id: 'math', name: 'Mathematics' }, { id: 'science', name: 'Science' }]
const teacher: TeacherDetails = { id: 'teacher', employee_code: 'RDHS-T-26-0001-3', full_name: 'Synthetic Teacher', email: 'teacher@rdhs.com', phone: '9999999999', subject_ids: ['math'], eligible_class_ids: ['five', 'six'], assigned_class_id: null, assigned_section_id: null,
  profile: { aadhaar: '123456789012', joining_date: '2026-07-01', qualifications: 'B.Ed.', designation: 'Subject teacher', experience: [{ school_name: 'Previous School One', designation: 'Assistant teacher', start_year: 2015, end_year: 2018, subjects: 'Mathematics', remarks: '' }, { school_name: 'Previous School Two', designation: 'Teacher', start_year: 2018, end_year: 2025, subjects: 'Mathematics', remarks: '' }] },
  schedule: [{ id: 'slot-one', session_name: '2026-27', class_name: '5', section_name: 'A', subject_name: 'Mathematics', weekday: 0, period_number: 1, start_minute: 540, end_minute: 580 }, { id: 'slot-two', session_name: '2026-27', class_name: '6', section_name: 'B', subject_name: 'Mathematics', weekday: 1, period_number: 2, start_minute: 610, end_minute: 650 }],
}
beforeEach(() => {
  mocks.api.mockReset()
  mocks.api.mockImplementation((path: string, init?: RequestInit) => Promise.resolve(
    init?.method === 'POST' && path==='/school/certificates' ? {id:'doc',recipient_type:'TEACHER',certificate_type:'ID_CARD',certificate_no:'RDHS-STAFF-2026-00001',recipient_name:teacher.full_name,recipient_code:teacher.employee_code,issued_at:'2026-12-28',snapshot_data:{school_name:'R D H S School',school_code:'RDHS',teacher_name:teacher.full_name,employee_code:teacher.employee_code,designation:'Teacher',issued_on:'2026-12-28',issued_by:'School Admin'}} :
    path.startsWith('/school/certificates')?[]:path==='/school/setup/sessions'?[{id:'session',name:'2026-27',is_active:true,end_date:'2099-06-30'}]:path === '/school/setup/classes' ? classes : path === '/school/setup/subjects' ? subjects : path === '/school/setup/sections' || path.endsWith('/documents') ? [] : path === '/school/teachers' ? [teacher] : teacher,
  ))
})

it('keeps teacher Aadhaar masked until an authorized user chooses reveal',async()=>{
 render(<MemoryRouter initialEntries={['/teachers/teacher']}><Routes><Route path="/teachers/:teacherId" element={<TeacherProfilePage/>}/></Routes></MemoryRouter>)
 await screen.findByRole('button',{name:'Show Aadhaar number'})
 expect(screen.queryByText('123456789012')).toBeNull()
 fireEvent.click(screen.getByRole('button',{name:'Show Aadhaar number'}))
 expect(screen.getByText('123456789012')).toBeTruthy()
 fireEvent.click(screen.getByRole('button',{name:'Hide Aadhaar number'}))
 expect(screen.queryByText('123456789012')).toBeNull()
})
afterEach(() => { cleanup(); vi.restoreAllMocks() })

describe('individual teacher pages', () => {
  it('opens a full profile from a table row with a disabled photo area', async () => {
    render(<MemoryRouter initialEntries={['/teachers']}><Routes><Route path="/teachers" element={<TeachersPage />} /><Route path="/teachers/:teacherId" element={<TeacherProfilePage />} /></Routes></MemoryRouter>)
    await screen.findByText('Synthetic Teacher')
    fireEvent.click(screen.getByText('Synthetic Teacher'))
    await screen.findByRole('heading', { name: 'Synthetic Teacher' })
    expect((screen.getByRole('button', { name: 'Upload photo' }) as HTMLButtonElement).disabled).toBe(true)
    expect(screen.getByText('5, 6')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Experience' }))
    expect(screen.getByText('Previous School One')).toBeTruthy()
    expect(screen.getByText('Previous School Two')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Teaching & Schedule' }))
    expect(screen.getByRole('rowheader', { name: 'Monday' })).toBeTruthy()
    expect(screen.getByRole('rowheader', { name: 'Tuesday' })).toBeTruthy()
    expect(screen.getByText('Class 5 / A')).toBeTruthy()
    expect(screen.getByText('Class 6 / B')).toBeTruthy()
  })

  it('creates a teacher with explicit teaching classes and multiple previous jobs', async () => {
    const onSaved = vi.fn()
    render(<TeacherForm classes={classes} sections={[]} subjects={subjects} onSaved={onSaved} onCancel={vi.fn()} />)
    fireEvent.change(screen.getByLabelText('Full name'), { target: { value: 'New Teacher' } })
    fireEvent.click(screen.getByRole('checkbox', { name: 'Class 5 -' }))
    fireEvent.click(screen.getByRole('checkbox', { name: 'Mathematics' }))
    for (let index = 0; index < 2; index++) fireEvent.click(screen.getByRole('button', { name: 'Add experience' }))
    for (let index = 0; index < 2; index++) {
      fireEvent.change(screen.getAllByLabelText('School / organisation')[index], { target: { value: `Previous School ${index + 1}` } })
      // The main profile also has a Designation input.
      fireEvent.change(screen.getAllByLabelText('Designation')[index + 1], { target: { value: 'Teacher' } })
      fireEvent.change(screen.getAllByLabelText('From year')[index], { target: { value: String(2010 + index * 5) } })
      fireEvent.change(screen.getAllByLabelText('To year (blank if ongoing)')[index], { target: { value: String(2014 + index * 5) } })
    }
    fireEvent.submit(screen.getByRole('button', { name: 'Save teacher' }).closest('form')!)
    await waitFor(() => expect(onSaved).toHaveBeenCalledOnce())
    const request = mocks.api.mock.calls.find(([path, init]) => path === '/school/teachers' && init?.method === 'POST')!
    const body = JSON.parse(request[1].body)
    expect(body.eligible_class_ids).toEqual(['five'])
    expect(body.eligible_class_sections).toEqual([{class_id:'five',section_id:null}])
    expect(body.subject_ids).toEqual(['math'])
    expect(body.profile.experience).toHaveLength(2)
    expect(body.profile.experience[1].end_year).toBe(2019)
  })

  it('generates and prints a basic teacher document', async () => {
    const print = vi.spyOn(window, 'print').mockImplementation(() => undefined)
    render(<MemoryRouter initialEntries={['/teachers/teacher?tab=documents']}><Routes><Route path="/teachers/:teacherId" element={<TeacherProfilePage />} /></Routes></MemoryRouter>)
    await screen.findByText('No documents issued yet.')
    fireEvent.click(screen.getByRole('button',{name:'Issue document'}))
    chooseDropdown(await within(screen.getByRole('dialog')).findByRole('combobox',{name:'Document type'}),'ID_CARD')
    fireEvent.submit(within(screen.getByRole('dialog')).getByRole('button',{name:'Issue document'}).closest('form')!)
    await screen.findByText('RDHS-STAFF-2026-00001')
    fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Print / Save PDF' }))
    expect(print).toHaveBeenCalledOnce()
  })
})
