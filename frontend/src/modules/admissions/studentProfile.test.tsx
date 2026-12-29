// @vitest-environment jsdom
vi.mock('../../core/permissions', async (original) => ({ ...await original<typeof import('../../core/permissions')>(), usePermissions: () => ({ role: 'GLOBAL_ADMIN', canRead: () => true, canWrite: () => true }) }))
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { EnrollmentModal } from './EnrollmentModal'
import { StudentProfilePage } from './StudentProfilePage'
import { informationDraft, informationPayload, type StudentProfile } from './studentProfile'

const mocks = vi.hoisted(() => ({ api: vi.fn() }))
vi.mock('../../core/apiClient', () => ({ api: (...args: unknown[]) => mocks.api(...args) }))
const student: StudentProfile = {
  id: 'student', admission_no: 'RDHS-S-26-0001-3', full_name: 'Synthetic Student', gender: null, dob: null,
  guardian_name: 'Synthetic Guardian', guardian_phone: '9999999999', profile_complete: true,
  profile: { aadhaar: '900000000001', father_name: 'Synthetic Father', father_aadhaar: '900000000002', mother_name: 'Synthetic Mother', mother_aadhaar: '900000000003', emergency_contact_name: 'Synthetic Contact', emergency_contact_phone: '9999999999', address: 'Synthetic address' },
  siblings: [{ id: 'sibling', full_name: 'Synthetic Sibling', admission_no: 'RDHS-S-26-0002-1', class_name: '6', section_name: 'B', session_name: '2026-27' }],
  enrollments: [{ id: 'enrollment', academic_session_id: 'session', session_name: '2026-27', start_date: '2026-07-01', end_date: '2027-06-30', is_active: true, class_id: 'class', class_name: '5', section_id: 'section', section_name: 'A', roll_no: 1, status: 'ACTIVE', remarks: 'Current session remarks', marks_obtained: '85', maximum_marks: '100', percentage: '85', results: [{ id: 'result', enrollment_id: 'enrollment', subject_id: 'math', subject_name: 'Mathematics', assessment_name: 'Annual examination', marks_obtained: '85', maximum_marks: '100', remarks: 'Good progress' }] }],
}
beforeEach(() => { mocks.api.mockReset() })
afterEach(cleanup)

describe('student record page and final enrollment', () => {
  it('requires Aadhaar, parent and emergency details, with other new fields optional', async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined)
    render(<EnrollmentModal name="Synthetic Student" guardian="Synthetic Guardian" guardianPhone="9999999999" placement={{ academic_session_id: 'session', class_id: 'class', section_id: '', roll_no: '1' }} sessions={[{ id: 'session', name: 'Current session', is_active: true, end_date: '2099-06-30' }]} classes={[{ id: 'class', name: '5' }]} sections={[]} busy={false} onPlacement={vi.fn()} onRoll={vi.fn()} onSubmit={onSubmit} onClose={vi.fn()} />)
    fireEvent.submit(screen.getByRole('button', { name: 'Next' }).closest('form')!)
    const form = screen.getByRole('button', { name: 'Complete enrollment' }).closest('form')!
    expect(form.checkValidity()).toBe(false)
    const values: Array<[RegExp, string]> = [[/Student Aadhaar/, '900000000001'], [/Father.*name/, 'Synthetic Father'], [/Father.*Aadhaar/, '900000000002'], [/Mother.*name/, 'Synthetic Mother'], [/Mother.*Aadhaar/, '900000000003'], [/Contact name/, 'Synthetic Contact'], [/Contact phone/, '9999999999']]
    for (const [label, value] of values) fireEvent.change(screen.getByLabelText(label), { target: { value } })
    expect((screen.getByLabelText('Date of birth') as HTMLInputElement).required).toBe(false)
    expect((screen.getByLabelText('Residential address') as HTMLInputElement).required).toBe(false)
    expect(form.checkValidity()).toBe(true)
    fireEvent.submit(form)
    await waitFor(() => expect(onSubmit).toHaveBeenCalledOnce())
    const payload = informationPayload(onSubmit.mock.calls[0][0])
    expect(payload.dob).toBeNull()
    expect(payload.gender).toBeNull()
    expect(payload.profile.address).toBeNull()
    expect(payload.profile.aadhaar).toBe('900000000001')
  })

  it('shows sectioned information, masked Aadhaar, siblings, session records and document options', async () => {
    mocks.api.mockImplementation((path: string) => Promise.resolve(path.endsWith('/documents') ? [] : student))
    render(<MemoryRouter initialEntries={['/students/student']}><Routes><Route path="/students/:studentId" element={<StudentProfilePage />} /></Routes></MemoryRouter>)
    await screen.findByRole('heading', { name: 'Synthetic Student' })
    expect(screen.getByText('Synthetic Father')).toBeTruthy()
    expect(screen.queryByText('900000000001')).toBeNull()
    expect(screen.getByRole('link', { name: /Synthetic Sibling/ }).getAttribute('href')).toBe('/students/sibling')
    fireEvent.click(screen.getByRole('button', { name: 'Show Aadhaar numbers' }))
    expect(screen.getByText('900000000001')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Academic History' }))
    expect(screen.getByText('Session 2026-27')).toBeTruthy()
    expect(screen.getByText('Current session remarks')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Documents' }))
    for (const label of ['Student ID card', 'Report card', 'Bonafide certificate']) expect(screen.getByText(label)).toBeTruthy()
    expect(screen.getAllByRole('button', { name: 'Generate' }).every((button) => !(button as HTMLButtonElement).disabled)).toBe(true)
    await screen.findByText('No documents generated yet.')
  })

  it('shows subject results and the existing fees history on separate tabs', async () => {
    mocks.api.mockImplementation((path: string) => Promise.resolve(path === '/school/students/student' ? student : path === '/school/setup/subjects' ? [{ id: 'math', name: 'Mathematics' }] : { student_id: 'student', admission_no: student.admission_no, name: student.full_name, history: [{ enrollment_id: 'enrollment', session_name: '2026-27', class_name: '5', section_name: 'A', session_fees: '100', total_collected: '25', session_due: '75' }], payments: [] }))
    render(<MemoryRouter initialEntries={['/students/student?tab=marks']}><Routes><Route path="/students/:studentId" element={<StudentProfilePage />} /></Routes></MemoryRouter>)
    await screen.findByText('Mathematics')
    expect(screen.getByText('Annual examination')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Fees' }))
    await screen.findByText('All-session fee history')
    expect(within(screen.getAllByRole('table')[0]).getByText('2026-27')).toBeTruthy()
    expect(mocks.api).toHaveBeenCalledWith('/school/fees/students/student')
  })

  it('preserves the draft fields when optional profile data is missing', () => {
    const draft = informationDraft({ ...student, gender: null, dob: null, profile: {} })
    expect(draft.profile.previous_school_name).toBe('')
    expect(informationPayload(draft).profile.previous_school_name).toBeNull()
  })
})
