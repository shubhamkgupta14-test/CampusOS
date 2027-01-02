// @vitest-environment jsdom
import { cleanup, render, screen, fireEvent, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { TeacherAttendancePage } from './TeacherAttendancePage'
const mocks=vi.hoisted(()=>({api:vi.fn()}))
vi.mock('../../core/permissions',()=>({usePermissions:()=>({role:'GLOBAL_ADMIN'})}))
vi.mock('../../core/apiClient',()=>({api:(...args:unknown[])=>mocks.api(...args)}))
beforeEach(()=>{vi.useFakeTimers({shouldAdvanceTime:true});vi.setSystemTime(new Date('2027-01-01T12:00:00'));let status='PRESENT';mocks.api.mockReset();mocks.api.mockImplementation((path:string,options?:RequestInit)=>{if(options?.method==='POST'){status=JSON.parse(String(options.body)).entries[0].status;return Promise.resolve({})}return Promise.resolve(path==='/school/events'?[]:{teachers:[{id:'teacher',full_name:'Teacher One',employee_code:'TEST-T-1'}],records:[{teacher_id:'teacher',attendance_date:'2027-01-01',status}]})})})
afterEach(()=>{cleanup();vi.useRealTimers()})
it('shows no class or section controls and enables Save only for changed attendance',async()=>{
 render(<TeacherAttendancePage/>);await screen.findByText('Teacher One');expect(screen.queryByRole('combobox',{name:/Class|Section/i})).toBeNull();const save=screen.getByRole('button',{name:'Save teacher attendance'}) as HTMLButtonElement;expect(save.disabled).toBe(true)
 fireEvent.click(screen.getByRole('button',{name:'Teacher One: PRESENT'}));expect(save.disabled).toBe(true)
 fireEvent.click(screen.getByRole('button',{name:'Teacher One: ABSENT'}));expect(save.disabled).toBe(false)
 fireEvent.click(save);expect(mocks.api.mock.calls.some(([,o])=>o?.method==='POST')).toBe(false);expect((screen.getByRole('button',{name:'Confirm attendance'}) as HTMLButtonElement).disabled).toBe(true);fireEvent.change(screen.getByLabelText('Reason for correction *'),{target:{value:'Corrected after reviewing the register'}});fireEvent.click(screen.getByRole('button',{name:'Confirm attendance'}));await waitFor(()=>expect(mocks.api.mock.calls.some(([,o])=>o?.method==='POST')).toBe(true));await waitFor(()=>expect((screen.getByRole('button',{name:'Save teacher attendance'}) as HTMLButtonElement).disabled).toBe(true))
})
