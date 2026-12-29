// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { StudentAttendanceTab } from './StudentAttendanceTab'
const mocks=vi.hoisted(()=>({api:vi.fn()}))
vi.mock('../../core/apiClient',()=>({api:(...args:unknown[])=>mocks.api(...args)}))
afterEach(cleanup)
it('loads a student month with recorded-day statistics and reloads another month',async()=>{
 mocks.api.mockResolvedValue([{date:'2026-12-01',status:'PRESENT'},{date:'2026-12-02',status:'ABSENT'}])
 render(<StudentAttendanceTab studentId="student"/>)
 await screen.findByText(/2 recorded days/)
 expect(screen.getByRole('img',{name:/Monthly attendance: Present 1.*Absent 1/})).toBeTruthy()
 fireEvent.change(screen.getByLabelText('Attendance month'),{target:{value:'2026-11'}})
 await screen.findByText(/2 recorded days/)
 expect(mocks.api.mock.calls.some(([path])=>path==='/school/students/student/attendance?month=2026-11-01')).toBe(true)
})
