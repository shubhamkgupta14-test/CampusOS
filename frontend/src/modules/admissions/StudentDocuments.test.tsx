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
beforeEach(() => {
  mocks.api.mockReset()
  mocks.api.mockImplementation((path: string, init?: RequestInit) => {
    if (init?.method === 'POST') {
      const body = JSON.parse(init.body as string)
      return Promise.resolve({ id: 'doc', kind: body.kind, document_no: 'RDHS-DOC-2026-00001', school_name: 'R D H S School', school_code: 'RDHS', student_name: student.full_name, admission_no: student.admission_no, dob: null, guardian_name: student.guardian_name, guardian_phone: student.guardian_phone, class_name: '5', section_name: null, roll_no: 1, session_name: record.session_name, assessment_name: body.assessment_name, issued_on: '2026-12-28', issued_by: 'School Admin', purpose: body.purpose, remarks: record.remarks, results: [result], total_obtained: '85', total_maximum: '100', percentage: '85' })
    }
    return Promise.resolve(path === '/school/setup/subjects' ? [{ id: 'math', name: 'Mathematics' }] : [])
  })
})
afterEach(() => { cleanup(); vi.restoreAllMocks() })

describe.each([['Student ID card', 'ID_CARD'], ['Report card', 'REPORT_CARD'], ['Bonafide certificate', 'BONAFIDE']])('printable %s', (label, kind) => {
  it('generates a saved document and prints a preview without Aadhaar', async () => {
    const print = vi.spyOn(window, 'print').mockImplementation(() => undefined)
    render(<StudentDocuments student={student} />)
    await screen.findByText('No documents generated yet.')
    const card = screen.getByRole('heading', { name: label }).closest('section')!
    fireEvent.click(within(card).getByRole('button', { name: 'Generate' }))
    let dialog = screen.getByRole('dialog')
    fireEvent.submit(within(dialog).getByRole('button', { name: 'Generate document' }).closest('form')!)
    await screen.findByText('RDHS-DOC-2026-00001')
    dialog = screen.getByRole('dialog')
    expect(within(dialog).getByRole('heading', { name: 'R D H S School' })).toBeTruthy()
    expect(within(dialog).queryByText('000001000001')).toBeNull()
    if (kind === 'REPORT_CARD') expect(within(dialog).getByText('85%')).toBeTruthy()
    const request = mocks.api.mock.calls.find(([, init]) => init?.method === 'POST')!
    expect(JSON.parse(request[1].body)).toMatchObject({ kind, enrollment_id: 'enrollment' })
    fireEvent.click(within(dialog).getByRole('button', { name: 'Print / Save PDF' }))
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
