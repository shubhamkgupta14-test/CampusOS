// @vitest-environment jsdom
import {cleanup,fireEvent,render,screen} from '@testing-library/react'
import {afterEach,beforeEach,expect,it,vi} from 'vitest'
import {ProfileDocuments} from './ProfileDocuments'
const mocks=vi.hoisted(()=>({api:vi.fn()}))
vi.mock('../../core/apiClient',()=>({api:mocks.api,apiBlob:vi.fn()}))
vi.mock('../../core/permissions',async original=>({...await original<typeof import('../../core/permissions')>(),usePermissions:()=>({role:'GLOBAL_ADMIN',canRead:()=>true,canWrite:()=>true})}))
beforeEach(()=>{mocks.api.mockReset();mocks.api.mockResolvedValue([])})
afterEach(cleanup)
it.each(['STUDENT','TEACHER'] as const)('puts %s uploads before issued history with both actions in the top row',async type=>{
 render(<ProfileDocuments recipient={{type,id:'recipient',name:'Test Person'}}/>)
 await screen.findByText('No uploaded documents yet.')
 const issue=screen.getByRole('button',{name:'Issue document'}),upload=screen.getByRole('button',{name:'Upload document'})
 expect(issue.parentElement).toBe(upload.parentElement)
 expect(screen.getByRole('heading',{name:'Uploaded documents'}).compareDocumentPosition(screen.getByRole('heading',{name:'Issued documents'})) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
 fireEvent.click(upload)
 expect(screen.getByRole('dialog',{name:'Upload document'})).toBeTruthy()
 expect(screen.getByText(/up to 2 MB/)).toBeTruthy()
})
