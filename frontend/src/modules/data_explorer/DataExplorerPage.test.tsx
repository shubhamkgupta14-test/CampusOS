import { chooseDropdown } from '../../components/ui/dropdownTest'
// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { DataExplorerPage } from './DataExplorerPage'
const mocks=vi.hoisted(()=>({api:vi.fn()}))
vi.mock('../../core/apiClient',()=>({api:(...args:unknown[])=>mocks.api(...args)}))
const identifier='c7071082-c54b-4837-88e7-21009d72000a'
beforeEach(()=>{mocks.api.mockReset();mocks.api.mockImplementation((path:string)=>Promise.resolve(path==='/data-explorer/schema'?[{key:'students',display_name:'Students',visible_columns:[{key:'full_name',label:'Full name'},{key:'guardian_phone',label:'Guardian phone'}],editable_columns:{full_name:{type:'string',max_length:160},guardian_phone:{type:'string',max_length:30}}}]:path.startsWith('/data-explorer/search')?[{table:'students',name:'Students',total:1,rows:[]}]:{total:1,rows:[{id:identifier,full_name:'Aarav Sharma',guardian_phone:'9000000000'}]}))})
afterEach(cleanup)
it('shows only human columns and confirms quick edits without sending immutable fields',async()=>{
 render(<DataExplorerPage/>);await screen.findByText('Aarav Sharma')
 expect(screen.queryByText(identifier)).toBeNull()
 fireEvent.click(screen.getByText('Aarav Sharma'))
 fireEvent.change(screen.getByDisplayValue('9000000000'),{target:{value:'9111111111'}})
 fireEvent.click(screen.getByRole('button',{name:'Save changes'}))
 expect(mocks.api.mock.calls.some(([,options])=>options?.method==='PATCH')).toBe(false)
 const dialogs=screen.getAllByRole('dialog')
 fireEvent.click(within(dialogs[dialogs.length-1]).getByRole('button',{name:'Save changes'}))
 await waitFor(()=>expect(mocks.api.mock.calls.some(([path,options])=>path===`/data-explorer/students/${identifier}`&&options?.method==='PATCH'&&options.body===JSON.stringify({guardian_phone:'9111111111'}))).toBe(true))
})
it('switches to global match counts without exposing record IDs',async()=>{
 render(<DataExplorerPage/>);await screen.findByText('Aarav Sharma')
 chooseDropdown(screen.getByRole('combobox',{name:'Table'}), '')
 await screen.findByRole('button',{name:/Students\s*1/})
 expect(screen.queryByText(identifier)).toBeNull()
})
