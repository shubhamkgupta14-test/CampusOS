// @vitest-environment jsdom
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react'
import {afterEach,beforeEach,expect,it,vi} from 'vitest'
import {MemoryRouter} from 'react-router-dom'
import {PasswordSetupPage} from './PasswordSetupPage'
const mocks=vi.hoisted(()=>({api:vi.fn(),login:vi.fn(),toast:vi.fn(),navigate:vi.fn()}))
vi.mock('../../core/AuthContext',()=>({useAuth:()=>({user:{role:'OFFICE_CLERK',must_set_password:true},loading:false,login:mocks.login,logout:vi.fn()})}))
vi.mock('../../core/apiClient',()=>({api:mocks.api}))
vi.mock('../../core/Toast',()=>({showToast:mocks.toast}))
vi.mock('react-router-dom',async original=>({...await original<typeof import('react-router-dom')>(),useNavigate:()=>mocks.navigate}))
beforeEach(()=>{vi.clearAllMocks();mocks.api.mockResolvedValue({});mocks.login.mockResolvedValue({role:'OFFICE_CLERK',mfa_setup_required:true})})
afterEach(cleanup)
it('sets a permanent password without asking for the temporary one again, then requires MFA',async()=>{
 render(<MemoryRouter><PasswordSetupPage/></MemoryRouter>)
 expect(screen.queryByLabelText('Current password')).toBeNull()
 fireEvent.change(screen.getByLabelText('New password'),{target:{value:'Permanent-password-123'}})
 fireEvent.change(screen.getByLabelText('Confirm new password'),{target:{value:'Permanent-password-123'}})
 fireEvent.click(screen.getByRole('button',{name:'Continue'}))
 await waitFor(()=>expect(mocks.navigate).toHaveBeenCalledWith('/setup/mfa',{replace:true}))
 expect(mocks.api).toHaveBeenCalledWith('/profile/password/initial',{method:'POST',body:JSON.stringify({new_password:'Permanent-password-123'})})
})
it('rejects mismatched confirmation before submitting',()=>{
 render(<MemoryRouter><PasswordSetupPage/></MemoryRouter>)
 fireEvent.change(screen.getByLabelText('New password'),{target:{value:'Permanent-password-123'}})
 fireEvent.change(screen.getByLabelText('Confirm new password'),{target:{value:'Different-password-123'}})
 fireEvent.click(screen.getByRole('button',{name:'Continue'}))
 expect(mocks.api).not.toHaveBeenCalled()
 expect(mocks.toast).toHaveBeenCalledWith('Passwords do not match.')
})
