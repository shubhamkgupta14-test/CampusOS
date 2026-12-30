// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { PromotionPage } from './PromotionPage'
import { chooseDropdown } from '../../components/ui/dropdownTest'
const mocks=vi.hoisted(()=>({api:vi.fn()}))
vi.mock('../../core/apiClient',()=>({api:(...args:unknown[])=>mocks.api(...args)}))
vi.mock('../../core/permissions',()=>({usePermissions:()=>({canWrite:()=>true})}))
afterEach(cleanup)
it('commits only selected students and leaves deselected enrollments out of the transaction',async()=>{
 const roster=[{id:'s1',enrollment_id:'e1',full_name:'Aarav',admission_no:'S1',roll_no:1,processed_action:null},{id:'s2',enrollment_id:'e2',full_name:'Riya',admission_no:'S2',roll_no:2,processed_action:null}]
 mocks.api.mockImplementation((path:string,options?:{method:string})=>Promise.resolve(
  path==='/school/setup/sessions'?[{id:'current',name:'Current',start_date:'2026-01-01',end_date:'2099-12-31',is_active:true},{id:'next',name:'Next',start_date:'2100-01-01',end_date:'2100-12-31',is_active:false}]:
  path==='/school/setup/classes'?[{id:'five',name:'5'},{id:'six',name:'6'}]:
  path==='/school/setup/sections'?[]:
  options?.method==='POST'?{processed:1,skipped:0,results:[]}:roster))
 render(<MemoryRouter><PromotionPage/></MemoryRouter>)
 chooseDropdown(await screen.findByRole('combobox',{name:'Class'}),'five')
 await screen.findByText('Riya')
 fireEvent.click(screen.getByRole('checkbox',{name:'Select Riya'}))
 fireEvent.click(screen.getByRole('button',{name:'Review & commit rollover'}))
 expect(screen.getByText(/Process 1 students/)).toBeTruthy()
 fireEvent.click(screen.getByRole('button',{name:'Commit rollover'}))
 await waitFor(()=>expect(mocks.api.mock.calls.some(([path])=>path==='/school/enrollments/promote')).toBe(true))
 const call=mocks.api.mock.calls.find(([path])=>path==='/school/enrollments/promote')!
 expect(JSON.parse(call[1].body).entries).toEqual([{enrollment_id:'e1',action:'PROMOTE'}])
})
