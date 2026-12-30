import { chooseDropdown } from '../../components/ui/dropdownTest'
// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { FeeStructuresPage } from './FeeStructuresPage'
const mocks=vi.hoisted(()=>({api:vi.fn()}))
vi.mock('../../core/apiClient',()=>({api:(...args:unknown[])=>mocks.api(...args)}))
vi.mock('../../core/permissions',()=>({usePermissions:()=>({canWrite:()=>false})}))
const sessions=[{id:'old',name:'2025-26',start_date:'2025-07-01',end_date:'2026-06-30',is_active:false},{id:'current',name:'2026-27',start_date:'2026-07-01',end_date:'2099-06-30',is_active:true}]
const components=[{id:'old-tuition',academic_session_id:'old',class_id:'five',name:'Old tuition',kind:'MONTHLY',amount:'150',locked:false},{id:'current-tuition',academic_session_id:'current',class_id:'five',name:'Current tuition',kind:'MONTHLY',amount:'200',locked:false}]
beforeEach(()=>{mocks.api.mockReset();mocks.api.mockImplementation((path:string)=>Promise.resolve(path==='/school/setup/sessions'?sessions:path==='/school/setup/classes'?[{id:'five',name:'5'}]:path==='/school/branding'?{name:'R D H S School',school_code:'RDHS'}:path.includes('?academic_session_id=')?components.filter(c=>c.academic_session_id===path.split('=')[1]):components))})
afterEach(()=>{cleanup();vi.restoreAllMocks()})
it('keeps session and class in group headers and groups all-session records separately',async()=>{
 render(<MemoryRouter><FeeStructuresPage/></MemoryRouter>)
 await screen.findByText('Current tuition')
 expect(screen.queryByRole('columnheader',{name:'Session'})).toBeNull()
 expect(screen.queryByRole('columnheader',{name:'Class'})).toBeNull()
 expect(screen.getByRole('heading',{name:'Class 5'})).toBeTruthy()
 expect(within(screen.getByRole('table')).getByText('Monthly')).toBeTruthy()
 expect(screen.queryByText('Old tuition')).toBeNull()
 chooseDropdown(screen.getByRole('combobox',{name:'Academic session'}), '')
 fireEvent.click(screen.getByRole('button',{name:'Apply filter'}))
 expect(screen.getAllByRole('heading',{name:'Class 5'})).toHaveLength(2)
 expect(screen.getByText('Old tuition')).toBeTruthy()
})
it('prints the chosen historical class/session for a read-only role',async()=>{
 const print=vi.spyOn(window,'print').mockImplementation(()=>undefined)
 render(<MemoryRouter><FeeStructuresPage/></MemoryRouter>)
 await screen.findByText('Current tuition')
 chooseDropdown(screen.getByRole('combobox',{name:'Academic session'}), '')
 fireEvent.click(screen.getByRole('button',{name:'Apply filter'}))
 fireEvent.click(screen.getByRole('button',{name:'Print Class 5 / 2025-26'}))
 await screen.findByText('R D H S School')
 const modal=screen.getByRole('dialog')
 expect(within(modal).getByRole('combobox',{name:'Academic session'}).getAttribute('data-value')).toBe('old')
 expect(within(modal).getByRole('combobox',{name:'Fee structure class'}).getAttribute('data-value')).toBe('five')
 expect(mocks.api.mock.calls.some(([path])=>path==='/school/fees/components?academic_session_id=old')).toBe(true)
 const button=within(modal).getByRole('button',{name:'Print / Save PDF'}) as HTMLButtonElement
 expect(button.disabled).toBe(false)
 fireEvent.click(button)
 expect(print).toHaveBeenCalledOnce()
})
