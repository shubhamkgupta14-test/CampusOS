// @vitest-environment jsdom
vi.mock('../../core/permissions', async (original) => ({ ...await original<typeof import('../../core/permissions')>(), usePermissions: () => ({ role: 'GLOBAL_ADMIN', canRead: () => true, canWrite: () => true }) }))
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { AttendancePage } from '../../modules/attendance/AttendancePage'
import { FeeRegisterPage } from '../../modules/fees/FeeRegisterPage'
import { currency } from '../../modules/fees/money'
import type { Ledger } from '../../modules/fees/types'

const mocks = vi.hoisted(() => ({ api: vi.fn() }))
vi.mock('../../core/apiClient', () => ({ api: (...args: unknown[]) => mocks.api(...args) }))
const session = { id: 'session', name: '2026-27', is_active: true, end_date: '2099-06-30' }
const students = Array.from({ length: 26 }, (_, i) => ({ id: `student-${i + 1}`, full_name: `Student ${String(i + 1).padStart(2, '0')}`, academic_session_id: session.id, class_id: 'class-five', section_id: null, admission_no: `RDHS-S-${i + 1}`, roll_no: i + 1 }))
const ledger: Ledger[] = students.map((student) => ({
  enrollment_id: `enrollment-${student.id}`, student_id: student.id, admission_no: student.admission_no,
  name: student.full_name, academic_session_id: session.id, session_name: session.name,
  class_id: student.class_id, class_name: '5', section_id: null, section_name: '-', previous_due: '0',
  session_fees: '100', total_collected: '25', session_due: '75', due: '75', configured: true,
  monthly_component_id: 'tuition', monthly_amount: '100', months: [], other: [],
}))
beforeEach(() => { mocks.api.mockReset() })
afterEach(cleanup)

describe('specialized paginated lists', () => {
  it('shows the previous calendar day without applying its status to today', async () => {
    mocks.api.mockImplementation((path: string) => Promise.resolve(
      path === '/school/setup/sessions' ? [session] : path === '/school/setup/classes' ? [{ id: 'class-five', name: '5' }] : path === '/school/students' ? students.slice(0, 2) : path.endsWith('attendance_date=2026-12-31') ? [{ student_id: 'student-1', status: 'ABSENT' }] : path.endsWith('attendance_date=2027-01-01') ? [{ student_id: 'student-1', status: 'LATE' }] : [],
    ))
    render(<AttendancePage />)
    fireEvent.click(await screen.findByRole('button', { name: 'Filter and sort' }))
    await screen.findByRole('option', { name: session.name })
    fireEvent.change(screen.getByLabelText('Date'), { target: { value: '2027-01-01' } })
    fireEvent.change(screen.getByRole('combobox', { name: 'Class' }), { target: { value: 'class-five' } })
    fireEvent.click(screen.getByRole('button', { name: 'Show results' }))
    await waitFor(() => expect((screen.getByRole('button', { name: 'Save attendance' }) as HTMLButtonElement).disabled).toBe(false))
    const first = screen.getByText('Student 01').closest('tr')!
    expect(screen.getByRole('columnheader', { name: /Today.*1/ })).toBeTruthy()
    expect(within(first).getByRole('button', { name: 'Student 01: LATE' }).getAttribute('aria-pressed')).toBe('true')
    expect(within(screen.getByText('Student 02').closest('tr')!).getAllByRole('button').every(button => button.getAttribute('aria-pressed') === 'false')).toBe(true)
    fireEvent.click(screen.getByRole('button', { name: 'Save attendance' }))
    expect(mocks.api.mock.calls.some(([path,options])=>path==='/school/attendance'&&options?.method==='POST')).toBe(false)
    fireEvent.click(screen.getByRole('button', { name: 'Confirm attendance' }))
    await waitFor(() => expect(mocks.api.mock.calls.some(([path, options]) => path === '/school/attendance' && options?.method === 'POST')).toBe(true))
    const save = mocks.api.mock.calls.find(([path, options]) => path === '/school/attendance' && options?.method === 'POST')!
    expect(JSON.parse(save[1].body).entries[0].status).toBe('LATE')
  })
  it('preserves attendance choices across pages and saves the full class roster', async () => {
    mocks.api.mockImplementation((path: string) => Promise.resolve(
      path === '/school/setup/sessions' ? [session] : path === '/school/setup/classes' ? [{ id: 'class-five', name: '5' }] : path === '/school/students' ? students : [],
    ))
    render(<AttendancePage />)
    fireEvent.click(await screen.findByRole('button', { name: 'Filter and sort' }))
    await screen.findByRole('option', { name: session.name })
    expect((screen.getByRole('combobox', { name: 'Active session' }) as HTMLSelectElement).value).toBe(session.id)
    fireEvent.change(screen.getByRole('combobox', { name: 'Active session' }), { target: { value: session.id } })
    fireEvent.change(screen.getByRole('combobox', { name: 'Class' }), { target: { value: 'class-five' } })
    fireEvent.click(screen.getByRole('button', { name: 'Show results' }))
    await screen.findByText('1–10 of 26 records')
    fireEvent.click(within(screen.getByText('Student 01').closest('tr')!).getByRole('button', { name: 'Student 01: ABSENT' }))
    fireEvent.click(screen.getByRole('button', { name: 'Next page' }))
    expect(screen.queryByText('Student 01')).toBeNull()
    fireEvent.click(within(screen.getByText('Student 11').closest('tr')!).getByRole('button', { name: 'Student 11: LATE' }))
    fireEvent.click(screen.getByRole('button', { name: 'First page' }))
    expect(within(screen.getByText('Student 01').closest('tr')!).getByRole('button', { name: 'Student 01: ABSENT' }).getAttribute('aria-pressed')).toBe('true')
    fireEvent.click(screen.getByRole('button', { name: 'Save attendance' }))
    expect(mocks.api.mock.calls.some(([path,options])=>path==='/school/attendance'&&options?.method==='POST')).toBe(false)
    fireEvent.click(screen.getByRole('button', { name: 'Confirm attendance' }))
    await waitFor(() => expect(mocks.api.mock.calls.some(([path, options]) => path === '/school/attendance' && options?.method === 'POST')).toBe(true))
    const save = mocks.api.mock.calls.find(([path, options]) => path === '/school/attendance' && options?.method === 'POST')!
    const entries = JSON.parse(save[1].body).entries
    expect(entries).toHaveLength(26)
    expect(entries.find((entry: { student_id: string }) => entry.student_id === 'student-1').status).toBe('ABSENT')
    expect(entries.find((entry: { student_id: string }) => entry.student_id === 'student-11').status).toBe('LATE')
    expect(entries.find((entry: { student_id: string }) => entry.student_id === 'student-26').status).toBe('PRESENT')
    fireEvent.click(screen.getByRole('button', { name: 'Mark all present' }))
    fireEvent.click(screen.getByRole('button', { name: 'Last page' }))
    expect(screen.getByText('21–26 of 26 records')).toBeTruthy()
  })

  it('paginates the fee register while keeping totals over all filtered students', async () => {
    mocks.api.mockImplementation((path: string) => Promise.resolve(path === '/school/setup/sessions' ? [session] : ledger))
    render(<MemoryRouter><FeeRegisterPage /></MemoryRouter>)
    await screen.findByText('1–10 of 26 records')
    expect(within(screen.getByRole('table')).getAllByRole('row')).toHaveLength(11)
    expect(screen.getByText(currency('2600'))).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Next page' }))
    expect(screen.getByText('Student 11')).toBeTruthy()
    expect(screen.queryByText('Student 01')).toBeNull()
    expect(screen.getByText(currency('2600'))).toBeTruthy()
    fireEvent.change(screen.getByRole('textbox', { name: 'Search' }), { target: { value: 'Student 26' } })
    expect(screen.getByText('Student 26')).toBeTruthy()
    expect(screen.getByText('1–1 of 1 records')).toBeTruthy()
    expect(screen.getByText('Page 1 of 1')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Clear' }))
    fireEvent.change(screen.getByRole('combobox', { name: 'Records per page' }), { target: { value: '25' } })
    expect(within(screen.getByRole('table')).getAllByRole('row')).toHaveLength(26)
    expect(screen.getByText(currency('2600'))).toBeTruthy()
  })
})
