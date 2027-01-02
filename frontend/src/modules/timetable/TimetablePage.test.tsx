import { chooseDropdown } from '../../components/ui/dropdownTest'
// @vitest-environment jsdom
vi.mock('../../core/permissions', async (original) => ({ ...await original<typeof import('../../core/permissions')>(), usePermissions: () => ({ role: 'GLOBAL_ADMIN', canRead: () => true, canWrite: () => true }) }))
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { TimetablePage } from './TimetablePage'

const mocks = vi.hoisted(() => ({ api: vi.fn() }))
vi.mock('../../core/apiClient', () => ({ api: (...args: unknown[]) => mocks.api(...args) }))
const slot = { id: 'slot', class_id: 'five', section_id: null, class_name: '5', section_name: null, subject_id: 'math', subject_name: 'Mathematics', teacher_name: 'Math Teacher', teacher_id: 'teacher', weekday: 0, period_number: 1, start_minute: 540, end_minute: 580 }
beforeEach(() => {
  mocks.api.mockReset()
  mocks.api.mockImplementation((path: string) => Promise.resolve(
    path === '/school/setup/sessions' ? [{ id: 'session', name: '2026-27', is_active: true, end_date: '2099-06-30' }] :
    path.startsWith('/school/setup/classes/subject-assignments') ? [{class_id:'five',subject_ids:['math','science']},{class_id:'six',subject_ids:['math','science']}] :
    path === '/school/setup/classes' ? [{ id: 'five', name: '5' }, { id: 'six', name: '6' }] :
    path === '/school/setup/sections' ? [] :
    path === '/school/setup/subjects' ? [{ id: 'math', name: 'Mathematics' }, { id: 'science', name: 'Science' }] :
    path === '/school/teachers' ? [{ id: 'teacher', full_name: 'Math Teacher', subject_ids: ['math'] }, { id: 'science-teacher', full_name: 'Science Teacher', subject_ids: ['science'] }] :
    path.startsWith('/school/timetable/plans?') ? [{ class_id: 'five', section_id: null, weekdays: [0, 1], periods_per_day: 3, start_minute: 540, period_duration: 40, lunch_after_period: 1, lunch_duration: 30, schedule_mode: 'WEEKLY' }] :
    path.startsWith('/school/timetable/available-teachers?') ? { current_teacher_id: 'teacher', current_slot_id: 'slot', applies_to_days: [0], teachers: [
      { id: 'teacher', name: 'Math Teacher', status: 'CURRENT', can_assign: true, can_swap: false, reason: '', assignments: [{ id: 'slot', class_name: '5', section_name: null, subject_name: 'Mathematics', weekday: 0, start_minute: 540, end_minute: 580 }] },
      { id: 'idle', name: 'Available Teacher', status: 'AVAILABLE', can_assign: true, can_swap: false, reason: '', assignments: [] },
      { id: 'busy', name: 'Busy Teacher', status: 'BUSY', can_assign: false, can_swap: true, reason: '', assignments: [{ id: 'other-slot', class_name: '6', section_name: 'B', subject_name: 'Science', weekday: 0, start_minute: 540, end_minute: 580 }] },
    ] } :
    path.startsWith('/school/timetable?') ? [slot] : { periods_created: 12, classes_updated: 2 },
  ))
})
afterEach(() => { cleanup(); vi.restoreAllMocks() })

describe('school-wide timetable grids', () => {
  it('shows editable lesson cells, lunch and free periods without a period-list table', async () => {
    render(<TimetablePage />)
    const grid = await screen.findByRole('table', { name: /Class 5 \/ -/ })
    expect(within(grid).getByText('Mathematics')).toBeTruthy()
    expect(within(grid).getAllByText('Free')).toHaveLength(5)
    expect(within(grid).getByText('Lunch break · 30 minutes')).toBeTruthy()
    expect(within(grid).getByText('10:10–10:50')).toBeTruthy()
    expect(screen.getAllByRole('table')).toHaveLength(1)
    expect(screen.getByRole('button', { name: 'Edit Class 5 / - Monday period 1' })).toBeTruthy()
  })

  it('generates every class together with qualified teachers and lunch settings', async () => {
    render(<TimetablePage />)
    await screen.findByRole('table', { name: /Class 5 \/ -/ })
    fireEvent.click(screen.getByRole('button', { name: 'Generate school timetable' }))
    let dialog = screen.getByRole('dialog')
    fireEvent.submit(within(dialog).getByRole('button', { name: 'Next' }).closest('form')!)
    expect(within(dialog).getByRole('heading', { name: 'Class 5 / -' })).toBeTruthy()
    expect(within(dialog).getByRole('heading', { name: 'Class 6 / -' })).toBeTruthy()
    const teacher = within(dialog).getByRole('combobox', { name: 'Class 5 / - teacher 1' })
    expect(within(teacher).queryByRole('option', { name: 'Science Teacher' })).toBeNull()
    chooseDropdown(teacher, 'teacher')
    fireEvent.click(within(dialog).getByRole('checkbox', { name: /Replace the saved timetables/ }))
    fireEvent.submit(within(dialog).getByRole('button', { name: 'Review and generate' }).closest('form')!)
    dialog = screen.getByRole('heading', { name: 'Generate all school timetables?' }).closest('[role="dialog"]') as HTMLElement
    fireEvent.click(within(dialog).getByRole('button', { name: 'Generate entire school' }))
    await waitFor(() => expect(mocks.api.mock.calls.some(([path]) => path === '/school/timetable/generate-school')).toBe(true))
    const call = mocks.api.mock.calls.find(([path]) => path === '/school/timetable/generate-school')!
    const body = JSON.parse(call[1].body)
    expect(body.requirements).toHaveLength(4)
    expect(new Set(body.requirements.map((item: { class_id: string }) => item.class_id))).toEqual(new Set(['five', 'six']))
    expect(body.lunch_after_period).toBe(4)
    expect(body.lunch_duration).toBe(30)
    expect(body.replace_existing).toBe(true)
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())
  })

  it('suggests idle teachers and confirms a cell update', async () => {
    render(<TimetablePage />)
    await screen.findByRole('table', { name: /Class 5 \/ -/ })
    fireEvent.click(screen.getByRole('button', { name: 'Edit Class 5 / - Monday period 1' }))
    const dialog = screen.getByRole('dialog')
    await within(dialog).findByRole('table')
    expect(within(dialog).queryByRole('combobox', { name: 'Available teacher' })).toBeNull()
    expect(within(dialog).getByText('Assigned elsewhere')).toBeTruthy()
    expect(within(dialog).getAllByRole('row')[1].textContent).toContain('Math Teacher')
    expect(within(dialog).getByRole('heading',{name:'Current assignment'})).toBeTruthy()
    expect(within(dialog).getByText(/first period is reserved/)).toBeTruthy()
    fireEvent.click(within(dialog).getByRole('button', { name: 'Assign Available Teacher' }))
    fireEvent.click(screen.getByRole('button', { name: 'Confirm update' }))
    await waitFor(() => expect(mocks.api.mock.calls.some(([path]) => path === '/school/timetable/cell')).toBe(true))
    const call = mocks.api.mock.calls.find(([path]) => path === '/school/timetable/cell')!
    expect(JSON.parse(call[1].body)).toMatchObject({ class_id: 'five', section_id: null, weekday: 0, period_number: 1, subject_id: 'math', teacher_id: 'idle' })
  })

  it('shows busy class details and requests an atomic two-way teacher swap', async () => {
    render(<TimetablePage />)
    await screen.findByRole('table', { name: /Class 5 \/ -/ })
    fireEvent.click(screen.getByRole('button', { name: 'Edit Class 5 / - Monday period 1' }))
    const dialog = screen.getByRole('dialog')
    await within(dialog).findByRole('table')
    expect(within(dialog).getByText('6 / B · Science')).toBeTruthy()
    fireEvent.click(within(dialog).getByRole('button', { name: 'Swap with Busy Teacher' }))
    fireEvent.click(screen.getByRole('button', { name: 'Confirm update' }))
    await waitFor(() => expect(mocks.api.mock.calls.some(([path]) => path === '/school/timetable/cell/swap')).toBe(true))
    const call = mocks.api.mock.calls.find(([path]) => path === '/school/timetable/cell/swap')!
    expect(JSON.parse(call[1].body)).toMatchObject({ teacher_id: 'busy', expected_teacher_id: 'teacher', source_slot_id: 'slot', target_slot_id: 'other-slot', subject_id: 'math' })
  })

  it('prints a read-only timetable preview', async () => {
    const print = vi.spyOn(window, 'print').mockImplementation(() => undefined)
    render(<TimetablePage />)
    await screen.findByRole('table', { name: /Class 5 \/ -/ })
    fireEvent.click(screen.getByRole('button', { name: 'Print timetable' }))
    const dialog = screen.getByRole('dialog')
    expect(within(dialog).queryByRole('button', { name: /Edit Class/ })).toBeNull()
    fireEvent.click(within(dialog).getByRole('button', { name: 'Print / Save PDF' }))
    expect(print).toHaveBeenCalledOnce()
  })
})


it('deduplicates section names while filtering the matching section in every class',async()=>{
 const original=mocks.api.getMockImplementation()!
 mocks.api.mockImplementation((path:string)=>path==='/school/setup/sections'?Promise.resolve([{id:'5a',class_id:'five',name:'A'},{id:'5b',class_id:'five',name:'B'},{id:'6a',class_id:'six',name:'A'}]):original(path))
 render(<TimetablePage/>);await screen.findByRole('combobox',{name:'section'})
 chooseDropdown(screen.getByRole('combobox',{name:'section'}),'A')
 expect(screen.getAllByRole('heading',{name:/Class [56] \/ A/})).toHaveLength(2)
 expect(screen.queryByRole('heading',{name:'Class 5 / B'})).toBeNull()
})
