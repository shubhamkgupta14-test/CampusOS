// @vitest-environment jsdom
import {cleanup,fireEvent,render,screen,within} from '@testing-library/react'
import {afterEach,beforeEach,expect,it,vi} from 'vitest'
import {RowSetupPage} from './RowSetupPage'
const mocks=vi.hoisted(()=>({api:vi.fn()}))
vi.mock('../../core/apiClient',()=>({api:mocks.api}))
vi.mock('../../core/permissions',()=>({usePermissions:()=>({canWrite:()=>true})}))
beforeEach(()=>{mocks.api.mockReset();mocks.api.mockResolvedValue([])})
afterEach(cleanup)
it.each(['classes','subjects'] as const)('removes only the selected unsaved %s row and keeps at least one',async resource=>{
 render(<RowSetupPage resource={resource}/>)
 fireEvent.click(await screen.findByRole('button',{name:resource==='classes'?'Add class':'Add subject'}))
 const dialog=screen.getByRole('dialog'),kind=resource==='classes'?'class':'subject',label=resource==='classes'?'Class name':'Subject name'
 expect(within(dialog).getByRole('button',{name:`Remove ${kind} row 1`}).hasAttribute('disabled')).toBe(true)
 fireEvent.click(within(dialog).getByRole('button',{name:'Add row'}))
 fireEvent.click(within(dialog).getByRole('button',{name:'Add row'}))
 within(dialog).getAllByLabelText(label).forEach((input,index)=>fireEvent.change(input,{target:{value:['First','Middle','Last'][index]}}))
 fireEvent.click(within(dialog).getByRole('button',{name:`Remove ${kind} row 2`}))
 expect(within(dialog).getAllByLabelText(label).map(input=>(input as HTMLInputElement).value)).toEqual(['First','Last'])
 expect(mocks.api.mock.calls.some(([,init])=>init?.method)).toBe(false)
})
