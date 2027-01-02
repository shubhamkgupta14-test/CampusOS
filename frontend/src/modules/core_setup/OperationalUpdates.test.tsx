// @vitest-environment jsdom
import {cleanup,fireEvent,render,screen,waitFor,within} from '@testing-library/react'
import {afterEach,beforeEach,expect,it,vi} from 'vitest'
import {MemoryRouter} from 'react-router-dom'
import {chooseDropdown} from '../../components/ui/dropdownTest'
import {SetupDetails} from './SetupDetails'
import {SubjectDetails} from './SubjectDetails'
import {RoleDashboard} from './RoleDashboard'
import {BulkIdCardsModal} from '../certificates/BulkIdCardsModal'
import {FeeStructuresPage} from '../fees/FeeStructuresPage'
import {TeacherForm} from '../users/TeacherForm'
const mocks=vi.hoisted(()=>({api:vi.fn(),role:'GLOBAL_ADMIN'}))
vi.mock('../../core/apiClient',()=>({api:(...args:unknown[])=>mocks.api(...args)}))
vi.mock('../../core/permissions',async original=>({...await original<typeof import('../../core/permissions')>(),usePermissions:()=>({role:mocks.role,canRead:()=>true,canWrite:()=>true})}))
const classes=[{id:'five',name:'5'},{id:'six',name:'6'}],sections=[{id:'five-a',class_id:'five',name:'A'},{id:'five-b',class_id:'five',name:'B'},{id:'six-a',class_id:'six',name:'A'}],sessions=[{id:'session',name:'2026-27',is_active:true,end_date:'2099-06-30'}]
beforeEach(()=>{mocks.role='GLOBAL_ADMIN';mocks.api.mockReset();mocks.api.mockImplementation((path:string,init?:RequestInit)=>Promise.resolve(init?.method?[]:path==='/school/setup/classes'?classes:path==='/school/setup/sections'?sections:path==='/school/setup/sessions'?sessions:[]))})
afterEach(cleanup)
it('shows Academic setup progress with full-width shortcut cards',()=>{
 render(<MemoryRouter><RoleDashboard role="ACADEMIC_CONTROLLER" data={{today:'2027-01-02',setup:[false,false,false],active_session:null,counts:{classes:0,sections:0,subjects:0},attendance:{},fees:{annual:{collected:'0',due:'0'}}}} onChanged={vi.fn()}/></MemoryRouter>)
 expect(screen.getByRole('heading',{name:'Complete academic setup'})).toBeTruthy()
 const link=screen.getByRole('link',{name:'Timetable'})
 expect(link.parentElement?.className).toContain('xl:grid-cols-4')
 expect(link.closest('section')?.className).toContain('lg:col-span-2')
})
it('saves the selected teacher section without granting the sibling section',async()=>{
 render(<TeacherForm classes={classes} sections={sections} subjects={[{id:'math',name:'Math'}]} onSaved={vi.fn()} onCancel={vi.fn()}/>)
 fireEvent.change(screen.getByLabelText('Full name'),{target:{value:'New Teacher'}})
 fireEvent.click(screen.getByRole('checkbox',{name:'Class 5 B'}))
 fireEvent.click(screen.getByRole('checkbox',{name:'Math'}))
 fireEvent.submit(screen.getByRole('button',{name:'Save teacher'}).closest('form')!)
 await waitFor(()=>expect(mocks.api.mock.calls.some(([,init])=>init?.method==='POST')).toBe(true))
 const body=JSON.parse(mocks.api.mock.calls.find(([,init])=>init?.method==='POST')![1].body)
 expect(body.eligible_class_sections).toEqual([{class_id:'five',section_id:'five-b'}])
 expect(body.eligible_class_ids).toEqual(['five'])
})
it('bulk teacher ID cards accept multiple classes and individual sections',async()=>{
 render(<BulkIdCardsModal onClose={vi.fn()}/>)
 const picker=await screen.findByRole('combobox',{name:'Recipient type'})
 chooseDropdown(picker,'TEACHER')
 fireEvent.click(screen.getByRole('checkbox',{name:'5'}));fireEvent.click(screen.getByRole('checkbox',{name:'6'}))
 fireEvent.click(screen.getByRole('checkbox',{name:'5 B'}));fireEvent.click(screen.getByRole('checkbox',{name:'6 A'}))
 fireEvent.click(screen.getByRole('button',{name:'Generate A4 sheet'}))
 await waitFor(()=>expect(mocks.api.mock.calls.some(([path])=>path==='/school/certificates/bulk-id-cards')).toBe(true))
 const body=JSON.parse(mocks.api.mock.calls.find(([path])=>path==='/school/certificates/bulk-id-cards')![1].body)
 expect(body.recipient_type).toBe('TEACHER');expect(body.class_ids).toEqual(['five','six']);expect(body.section_ids).toEqual(['five-b','six-a'])
})
it('fee structure creation sends the common scope once with all added rows',async()=>{
 render(<MemoryRouter><FeeStructuresPage/></MemoryRouter>)
 fireEvent.click(await screen.findByRole('button',{name:'Add component'}))
 const modal=screen.getByRole('dialog')
 fireEvent.change(within(modal).getByLabelText('Monthly amount'),{target:{value:'150'}})
 fireEvent.click(within(modal).getByRole('button',{name:/Add row/}))
 const names=within(modal).getAllByLabelText('Component')
 fireEvent.change(names[1],{target:{value:'Exam'}})
 fireEvent.change(within(modal).getByLabelText('Amount'),{target:{value:'50'}})
 fireEvent.submit(within(modal).getByRole('button',{name:'Save'}).closest('form')!)
 await waitFor(()=>expect(mocks.api.mock.calls.some(([path])=>path==='/school/fees/components/batch')).toBe(true))
 const body=JSON.parse(mocks.api.mock.calls.find(([path])=>path==='/school/fees/components/batch')![1].body)
 expect(body).toEqual({academic_session_id:'session',class_id:'five',components:[{name:'Tuition',kind:'MONTHLY',amount:'150'},{name:'Exam',kind:'OTHER',amount:'50'}]})
})

it('shows imported room and capacity in the class detail modal',async()=>{
 mocks.api.mockResolvedValue({students:2,class_teacher:null,monitor:null,room_label:'Room 101',seat_limit:40,subjects:[{code:'MATH',name:'Mathematics'}],timetable_assignments:[]})
 render(<SetupDetails resource="classes" id="five" sectionId="five-a"/>)
 expect(await screen.findByText('Room 101')).toBeTruthy()
 expect(screen.getByText('40')).toBeTruthy()
})
it('shows imported subject category in subject details',async()=>{
 mocks.api.mockResolvedValue({code:'SPORTS',category:'ACTIVITY',teacher_count:0,teachers:[]})
 render(<SubjectDetails id="sports"/>)
 expect(await screen.findByText('ACTIVITY')).toBeTruthy()
})
