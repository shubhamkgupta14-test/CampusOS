// @vitest-environment jsdom
import {cleanup,render,screen,fireEvent,waitFor} from '@testing-library/react'
import {afterEach,expect,it,vi} from 'vitest'
import {CollectFees} from './CollectFees'
const mocks=vi.hoisted(()=>({api:vi.fn()}))
vi.mock('../../core/permissions',()=>({usePermissions:()=>({canWrite:()=>true})}))
vi.mock('../../core/apiClient',()=>({api:(...args:unknown[])=>mocks.api(...args)}))
afterEach(()=>{cleanup();mocks.api.mockReset()})
it('requires a reason and sends the discount separately from gross fees',async()=>{
 mocks.api.mockImplementation((path:string,options?:RequestInit)=>Promise.resolve(options?.method==='POST'?{id:'receipt'}:{name:'Student One',admission_no:'TEST-S-1',history:[{enrollment_id:'enrollment',academic_session_id:'session',session_name:'2026-27',class_name:'5',section_name:'A',session_fees:'150',total_collected:'0',session_due:'150',previous_due:'0',configured:true,monthly_component_id:'monthly',months:[{key:'2026-07',label:'Jul',due:'150'}],other:[]}],payments:[]}))
 render(<CollectFees initialId="TEST-S-1" activeSession="session" onClose={vi.fn()} onSaved={vi.fn()} onReceipt={vi.fn()}/>);await screen.findByText('Student One')
 fireEvent.change(screen.getByLabelText('Monthly tuition to settle'),{target:{value:'150'}});fireEvent.change(screen.getByLabelText('Discount amount'),{target:{value:'5'}});expect((screen.getByRole('button',{name:'Save payment'}) as HTMLButtonElement).disabled).toBe(true)
 fireEvent.change(screen.getByLabelText(/Discount reason/),{target:{value:'Small balance waived'}});expect((screen.getByRole('button',{name:'Save payment'}) as HTMLButtonElement).disabled).toBe(false);expect(screen.getByText(/Money to collect:/).textContent).toContain('145')
 fireEvent.click(screen.getByRole('button',{name:'Save payment'}));await waitFor(()=>expect(mocks.api.mock.calls.some(([,o])=>o?.method==='POST')).toBe(true));const call=mocks.api.mock.calls.find(([,o])=>o?.method==='POST')!;expect(JSON.parse(call[1].body)).toMatchObject({tuition_amount:'150',discount_amount:'5',discount_reason:'Small balance waived'})
})
