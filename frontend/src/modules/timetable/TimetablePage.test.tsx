// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { TimetablePage } from './TimetablePage'

const mocks = vi.hoisted(() => ({ api: vi.fn() }))
vi.mock('../../core/apiClient', () => ({ api: (...args: unknown[]) => mocks.api(...args) }))
const slot = { id: 'slot', class_id: 'five', section_id: null, class_name: '5', section_name: null, subject_name: 'Mathematics', teacher_name: 'Math Teacher', teacher_id: 'teacher', weekday: 0, period_number: 1, start_minute: 540, end_minute: 580 }
beforeEach(() => {
  mocks.api.mockReset()
  mocks.api.mockImplementation((path: string) => Promise.resolve(
    path === '/school/setup/sessions' ? [{ id: 'session', name: '2026-27', is_active: true, end_date: '2099-06-30' }] :
    path === '/school/setup/classes' ? [{ id: 'five', name: '5' }, { id: 'six', name: '6' }] :
    path === '/school/setup/sections' ? [] :
    path === '/school/setup/subjects' ? [{ id: 'math', name: 'Mathematics' }, { id: 'science', name: 'Science' }] :
    path === '/school/teachers' ? [{ id: 'teacher', full_name: 'Math Teacher', subject_ids: ['math'] }, { id: 'science-teacher', full_name: 'Science Teacher', subject_ids: ['science'] }] :
    path.startsWith('/school/timetable/plans?') ? [{ class_id: 'five', section_id: null, weekdays: [0, 1], periods_per_day: 3, start_minute: 540, period_duration: 40 }] :
    path.startsWith('/school/timetable?') ? [slot] : { periods_created: 5 },
  ))
})
afterEach(cleanup)

describe('office timetable', () => {
  it('shows the current weekly grid, including free periods', async () => {
    render(<TimetablePage />)
    const grid = await screen.findByRole('table', { name: 'Weekly timetable' })
    expect(within(grid).getByText('Mathematics')).toBeTruthy()
    expect(within(grid).getAllByText('Free')).toHaveLength(5)
    expect(within(grid).getByText('Period 3')).toBeTruthy()
    expect(screen.getByText('Current session · 2026-27')).toBeTruthy()
  })

  it('generates from teaching loads and offers only teachers assigned to a subject', async () => {
    render(<TimetablePage />)
    await screen.findByRole('table', { name: 'Weekly timetable' })
    fireEvent.click(screen.getByRole('button', { name: 'Add timetable' }))
    const dialog = screen.getByRole('dialog')
    fireEvent.change(within(dialog).getByRole('combobox', { name: 'Class' }), { target: { value: 'six' } })
    fireEvent.change(within(dialog).getByRole('combobox', { name: 'Subject' }), { target: { value: 'math' } })
    const teacher = within(dialog).getByRole('combobox', { name: 'Teacher' })
    expect(within(teacher).queryByRole('option', { name: 'Science Teacher' })).toBeNull()
    fireEvent.change(teacher, { target: { value: 'teacher' } })
    fireEvent.submit(within(dialog).getByRole('button', { name: 'Generate timetable' }).closest('form')!)
    await waitFor(() => expect(mocks.api.mock.calls.some(([path]) => path === '/school/timetable/generate')).toBe(true))
    const call = mocks.api.mock.calls.find(([path]) => path === '/school/timetable/generate')!
    const body = JSON.parse(call[1].body)
    expect(body.academic_session_id).toBe('session')
    expect(body.periods_per_day).toBe(8)
    expect(body.period_duration).toBe(40)
    expect(body.requirements).toEqual([{ class_id: 'six', section_id: null, subject_id: 'math', teacher_id: 'teacher', periods_per_week: 5 }])
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })
})
