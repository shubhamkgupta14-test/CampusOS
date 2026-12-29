// @vitest-environment jsdom
vi.mock('../../core/permissions', async (original) => ({ ...await original<typeof import('../../core/permissions')>(), usePermissions: () => ({ role: 'GLOBAL_ADMIN', canRead: () => true, canWrite: () => true }) }))
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { DashboardPage } from './DashboardPage'

const mocks = vi.hoisted(() => ({ api: vi.fn() }))
vi.mock('../../core/apiClient', () => ({ api: (...args: unknown[]) => mocks.api(...args) }))
const summary = { today: '2026-12-28', active_session: { id: 'session', name: '2026-27' }, counts: { students: 6, teachers: 2, classes: 1, sections: 2, subjects: 3, admissions: 4 }, setup: [true, true, true, true, true], fees_enabled: true, teacher_attendance: {PRESENT: 10,ABSENT: 2,LATE: 0,HALFDAY: 0,UNMARKED: 1},
  fees: { monthly: { collected: '150', due: '50' }, annual: { collected: '900', due: '300' } }, attendance: { PRESENT: 3, LATE: 1, ABSENT: 1, HALFDAY: 0, UNMARKED: 1 }, top_students: [{ id: 'student', name: 'Recorded Student', class_name: '5', percentage: 91 }], events: [{ date: '2026-12-31', title: '2026-27 · Session ends' }] }
beforeEach(() => mocks.api.mockReset())
afterEach(cleanup)
describe('school overview dashboard', () => {
  it('hides completed setup and switches between real monthly and annual fee figures', async () => {
    mocks.api.mockResolvedValue(summary)
    render(<MemoryRouter><DashboardPage /></MemoryRouter>)
    await screen.findByText('Fees collected & due')
    expect(screen.queryByText('Complete your school setup')).toBeNull()
    expect(screen.getByRole('img', { name: /Fees: Collected.*150.*Due.*50/ })).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Annual' }))
    expect(screen.getByRole('img', { name: /Fees: Collected.*900.*Due.*300/ })).toBeTruthy()
    expect(screen.getByRole('img', { name: /Today's attendance: Present 3.*Unmarked 1/ })).toBeTruthy()
    expect(screen.getByText('Recorded Student')).toBeTruthy()
    fireEvent.click(screen.getByRole('button',{name:'teachers'}))
    expect(screen.getByRole('img',{name:/Today's attendance: Present 10.*Absent 2/})).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: '2026-12-31' }))
    expect(screen.getByText('2026-27 · Session ends')).toBeTruthy()
  })
  it('shows only the summary widgets and progress when setup is incomplete', async () => {
    mocks.api.mockResolvedValue({ ...summary, setup: [true, true, false, false, false] })
    render(<MemoryRouter><DashboardPage /></MemoryRouter>)
    await screen.findByText('Complete your school setup')
    expect(screen.getByText('2 of 5')).toBeTruthy()
    expect(screen.getByText('Enrolled students')).toBeTruthy()
    expect(screen.getByText('Open admissions')).toBeTruthy()
    expect(screen.queryByRole('img')).toBeNull()
    expect(screen.queryByText('Fees collected & due')).toBeNull()
    expect(screen.queryByText('Academic event calendar')).toBeNull()
    expect(screen.queryByText('Top recorded results')).toBeNull()
    expect(screen.queryByText('Recorded Student')).toBeNull()
  })
  it('shows analytics empty states only after setup completes', async () => {
    mocks.api.mockResolvedValue({ ...summary, top_students: [], events: [] })
    render(<MemoryRouter><DashboardPage /></MemoryRouter>)
    await screen.findByText('Fees collected & due')
    expect(screen.getByText('Assessment results have not been recorded yet.')).toBeTruthy()
    expect(screen.getByText('No upcoming academic events recorded.')).toBeTruthy()
  })
})
