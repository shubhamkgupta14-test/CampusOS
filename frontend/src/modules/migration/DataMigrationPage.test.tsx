// @vitest-environment jsdom
import {cleanup,fireEvent,render,screen,waitFor,within} from '@testing-library/react'
import {afterEach,beforeEach,expect,it,vi} from 'vitest'
import {MemoryRouter} from 'react-router-dom'
import {chooseDropdown} from '../../components/ui/dropdownTest'
import {DataMigrationPage} from './DataMigrationPage'
import {can,pageResource} from '../../core/permissions'
const mocks=vi.hoisted(()=>({api:vi.fn(),blob:vi.fn(),toast:vi.fn()}))
vi.mock('../../core/apiClient',()=>({api:mocks.api,apiBlob:mocks.blob,ApiError:class extends Error{status=500}}))
vi.mock('../../core/Toast',()=>({showToast:mocks.toast}))
const report={summary:{classes:1,subjects:1,teachers:1,students:1},valid_by_entity:{classes:1,subjects:1,teachers:1,students:1},valid_count:4,invalid_count:0,error_count:0,errors:[],validation_key:'validated-files'}
beforeEach(()=>{vi.clearAllMocks();mocks.api.mockImplementation((path:string)=>Promise.resolve(path==='/school/setup/sessions'?[{id:'active',name:'Current session',is_active:true,start_date:'2026-01-01',end_date:'2099-06-30'},{id:'future',name:'Next session',is_active:false,start_date:'2099-07-01',end_date:'2100-06-30'},{id:'old',name:'Expired',is_active:false,start_date:'2020-01-01',end_date:'2020-12-31'}]:path==='/migration/validate'?report:{imported:{classes:1,sections:1,subjects:1,teachers:1,students:1,enrollments:1},opening_total:'1250.00',skipped:0,session_name:'Current session',replayed:false}))})
afterEach(cleanup)
async function open(){render(<MemoryRouter><DataMigrationPage/></MemoryRouter>);await screen.findByRole('combobox',{name:'Academic session'})}
function upload(name='school.xlsx'){fireEvent.change(screen.getByLabelText('Choose migration file'),{target:{files:[new File(['synthetic workbook'],name,{type:'application/octet-stream'})]}})}
it('defaults to the active session and excludes expired sessions',async()=>{
 await open();const session=screen.getByRole('combobox',{name:'Academic session'})
 expect(session.getAttribute('data-value')).toBe('active')
 fireEvent.click(session);expect(screen.queryByRole('option',{name:'Expired'})).toBeNull();fireEvent.click(screen.getByRole('option',{name:'Next session'}))
 expect(screen.queryByRole('button',{name:'Confirm & import'})).toBeNull()
})
it('validates the exact files, confirms, imports once and exposes completion links',async()=>{
 await open();upload();fireEvent.click(screen.getByRole('button',{name:'Validate files'}))
 await screen.findByText('All uploaded rows passed validation.')
 const validation=mocks.api.mock.calls.find(([path])=>path==='/migration/validate')!
 expect(validation[1].body.get('academic_session_id')).toBe('active')
 expect(validation[1].body.get('workbook')).toBeInstanceOf(File)
 fireEvent.click(screen.getByRole('button',{name:'Confirm & import'}))
 expect(mocks.api.mock.calls.some(([path])=>path==='/migration/commit')).toBe(false)
 fireEvent.click(within(screen.getByRole('dialog')).getByRole('button',{name:'Import records'}))
 await screen.findByRole('heading',{name:'Import complete'})
 const payload=mocks.api.mock.calls.find(([path])=>path==='/migration/commit')![1].body as FormData
 expect(payload.get('validation_key')).toBe('validated-files')
 expect(payload.get('skip_invalid')).toBe('false')
 expect(payload.get('request_id')).toMatch(/^[0-9a-f-]{36}$/)
 expect(screen.getByRole('link',{name:'Students'}).getAttribute('href')).toBe('/students?session=active')
 expect(screen.getByRole('link',{name:'Fees'}).getAttribute('href')).toBe('/fees?session=active')
})
it('blocks invalid imports until the user explicitly selects skip',async()=>{
 const original=mocks.api.getMockImplementation()!
 mocks.api.mockImplementation((path:string)=>path==='/migration/validate'?Promise.resolve({...report,valid_count:3,invalid_count:1,error_count:1,valid_by_entity:{...report.valid_by_entity,students:0},errors:[{sheet:'Students & Dues',row:2,field:'opening_balance',message:'Balance must be nonnegative'}]}):original(path))
 await open();upload();fireEvent.click(screen.getByRole('button',{name:'Validate files'}));await screen.findByText('Balance must be nonnegative')
 expect(screen.getByRole('button',{name:'Confirm & import'}).hasAttribute('disabled')).toBe(true)
 fireEvent.click(screen.getByRole('checkbox',{name:/Skip invalid rows/}))
 expect(screen.getByRole('button',{name:'Confirm & import'}).hasAttribute('disabled')).toBe(false)
 fireEvent.click(screen.getByRole('button',{name:'Confirm & import'}));fireEvent.click(within(screen.getByRole('dialog')).getByRole('button',{name:'Import records'}))
 await waitFor(()=>expect(mocks.api.mock.calls.some(([path])=>path==='/migration/commit')).toBe(true))
 expect(mocks.api.mock.calls.find(([path])=>path==='/migration/commit')![1].body.get('skip_invalid')).toBe('true')
})
it('clears validation when the session or files change',async()=>{
 await open();upload();fireEvent.click(screen.getByRole('button',{name:'Validate files'}));await screen.findByText('All uploaded rows passed validation.')
 chooseDropdown(screen.getByRole('combobox',{name:'Academic session'}),'future')
 expect(screen.queryByRole('button',{name:'Confirm & import'})).toBeNull()
 expect(screen.queryByText('All uploaded rows passed validation.')).toBeNull()
})
it('supports individual entity CSVs and rejects oversized files',async()=>{
 await open();fireEvent.click(screen.getByRole('button',{name:'Per-entity files'}));fireEvent.click(screen.getByRole('tab',{name:'Students & dues'}));upload('students.csv')
 fireEvent.click(screen.getByRole('button',{name:'Validate files'}));await screen.findByText('All uploaded rows passed validation.')
 expect(mocks.api.mock.calls.find(([path])=>path==='/migration/validate')![1].body.get('students')).toBeInstanceOf(File)
 fireEvent.change(screen.getByLabelText('Choose migration file'),{target:{files:[new File([new Uint8Array(2*1024*1024+1)],'large.csv')]}})
 expect(mocks.toast).toHaveBeenCalledWith('Choose a non-empty .csv or .xlsx file up to 2 MB.')
})
it('gives only Global Admin the page resource',()=>{
 expect(can('GLOBAL_ADMIN',pageResource('/data-migration'))).toBe(true)
 for(const role of ['ROOT','CLASS_TEACHER','OFFICE_CLERK','FEE_COLLECTOR','ACADEMIC_CONTROLLER','VIEWER'])expect(can(role,pageResource('/data-migration'))).toBe(false)
})

it('retries an uncertain import with the same request ID and files',async()=>{
 const original=mocks.api.getMockImplementation()!;let attempts=0
 mocks.api.mockImplementation((path:string,...args:unknown[])=>path==='/migration/commit'&&++attempts===1?Promise.reject(new Error('Network interrupted')):original(path,...args))
 await open();upload();fireEvent.click(screen.getByRole('button',{name:'Validate files'}));await screen.findByText('All uploaded rows passed validation.')
 fireEvent.click(screen.getByRole('button',{name:'Confirm & import'}));fireEvent.click(within(screen.getByRole('dialog')).getByRole('button',{name:'Import records'}))
 await waitFor(()=>expect(within(screen.getByRole('dialog')).getByRole('button',{name:'Import records'}).hasAttribute('disabled')).toBe(false))
 fireEvent.click(within(screen.getByRole('dialog')).getByRole('button',{name:'Import records'}))
 await screen.findByRole('heading',{name:'Import complete'})
 const requests=mocks.api.mock.calls.filter(([path])=>path==='/migration/commit')
 expect(requests).toHaveLength(2)
 expect(requests[0][1].body.get('request_id')).toBe(requests[1][1].body.get('request_id'))
 expect(requests[0][1].body.get('workbook')).toBe(requests[1][1].body.get('workbook'))
})
