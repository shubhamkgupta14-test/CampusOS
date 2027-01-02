// @vitest-environment jsdom
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react'
import {afterEach,beforeEach,expect,it,vi} from 'vitest'
import {AssessmentModal} from './AssessmentModal'
import {chooseDropdown} from '../../components/ui/dropdownTest'
import type {AcademicRecord} from './studentProfile'
const mocks=vi.hoisted(()=>({api:vi.fn()}))
vi.mock('../../core/apiClient',()=>({api:mocks.api}))
vi.mock('../../core/Toast',()=>({showToast:vi.fn()}))
const record:AcademicRecord={id:'enrollment',academic_session_id:'session',session_name:'2026-27',start_date:'2026-07-01',end_date:'2027-06-30',is_active:true,class_id:'five',class_name:'5',section_id:'a',section_name:'A',roll_no:1,status:'ACTIVE',remarks:'',marks_obtained:null,maximum_marks:null,percentage:null,results:[]}
beforeEach(()=>{mocks.api.mockReset();mocks.api.mockImplementation((_path:string,init?:RequestInit)=>Promise.resolve(init?.method==='POST'?{}:{subjects:[{id:'math',name:'Mathematics',code:'MATH'},{id:'eng',name:'English',code:'ENG'}]}))})
afterEach(cleanup)
it('loads only assigned class subjects and saves the entire assessment together',async()=>{
 const saved=vi.fn();render(<AssessmentModal studentId="student" record={record} onClose={()=>{}} onSaved={saved}/>)
 await screen.findByText('Mathematics')
 expect(mocks.api.mock.calls[0][0]).toBe('/school/students/student/results/entry?enrollment_id=enrollment')
 chooseDropdown(screen.getByRole('combobox',{name:'Assessment'}),'Unit test 1')
 fireEvent.change(screen.getByLabelText('Obtained / Mathematics'),{target:{value:'84'}})
 fireEvent.change(screen.getByLabelText('Obtained / English'),{target:{value:'91'}})
 chooseDropdown(screen.getByRole('combobox',{name:'Remarks / Mathematics'}),'__other')
 fireEvent.change(screen.getByLabelText('Other remarks / Mathematics'),{target:{value:'Improved reasoning'}})
 fireEvent.click(screen.getByRole('button',{name:'Save all results'}))
 await waitFor(()=>expect(saved).toHaveBeenCalledOnce())
 const call=mocks.api.mock.calls.find(([,init])=>init?.method==='POST')!
 expect(JSON.parse(call[1].body)).toEqual({enrollment_id:'enrollment',assessment_name:'Unit test 1',results:[{subject_id:'math',maximum_marks:'100',marks_obtained:'84',remarks:'Improved reasoning'},{subject_id:'eng',maximum_marks:'100',marks_obtained:'91',remarks:''}]})
 expect(mocks.api.mock.calls.some(([path])=>path==='/school/setup/subjects')).toBe(false)
})
it('blocks result entry until class subjects are configured',async()=>{
 mocks.api.mockResolvedValue({subjects:[]});render(<AssessmentModal studentId="student" record={record} onClose={()=>{}} onSaved={()=>{}}/>)
 await screen.findByText(/No subjects are assigned/)
 expect(screen.getByRole('button',{name:'Save all results'}).hasAttribute('disabled')).toBe(true)
})
