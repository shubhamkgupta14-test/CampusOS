// @vitest-environment jsdom
import {cleanup,fireEvent,render,screen,waitFor,within} from '@testing-library/react'
import {afterEach,beforeEach,expect,it,vi} from 'vitest'
import {UploadedDocuments} from './UploadedDocuments'
const mocks=vi.hoisted(()=>({role:'OFFICE_CLERK',api:vi.fn()}))
vi.mock('../../core/permissions',()=>({usePermissions:()=>({role:mocks.role,canRead:()=>true,canWrite:()=>true})}))
vi.mock('../../core/apiClient',()=>({api:mocks.api,apiBlob:vi.fn()}))
vi.mock('../../core/Toast',()=>({showToast:vi.fn()}))
beforeEach(()=>{mocks.role='OFFICE_CLERK';mocks.api.mockReset();mocks.api.mockResolvedValue([])})
afterEach(cleanup)
it('uploads a private student document as multipart data',async()=>{
 render(<UploadedDocuments recipientType="STUDENT" recipientId="student"/>)
 await screen.findByText('No uploaded documents yet.')
 fireEvent.click(screen.getByRole('button',{name:'Upload document'}))
 const dialog=screen.getByRole('dialog')
 fireEvent.change(within(dialog).getByLabelText('Document title'),{target:{value:'Birth certificate'}})
 const file=new File(['%PDF-1.4 test %%EOF'],'birth.pdf',{type:'application/pdf'})
 fireEvent.change(within(dialog).getByLabelText('File'),{target:{files:[file]}})
 fireEvent.submit(within(dialog).getByRole('button',{name:'Upload document'}).closest('form')!)
 await waitFor(()=>expect(mocks.api.mock.calls.some(([,init])=>init?.method==='POST')).toBe(true))
 const body=mocks.api.mock.calls.find(([,init])=>init?.method==='POST')![1].body as FormData
 expect(body.get('recipient_id')).toBe('student')
 expect(body.get('recipient_type')).toBe('STUDENT')
 expect(body.get('file')).toBe(file)
})
it.each(['CLASS_TEACHER','FEE_COLLECTOR','VIEWER','ROOT'])('never exposes uploads to %s',role=>{
 mocks.role=role;render(<UploadedDocuments recipientType="TEACHER" recipientId="teacher"/>)
 expect(screen.queryByRole('button',{name:'Upload document'})).toBeNull()
 expect(mocks.api).not.toHaveBeenCalled()
})
