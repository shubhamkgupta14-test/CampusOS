// @vitest-environment jsdom
import {cleanup,render,screen,waitFor,act} from '@testing-library/react'
import {afterEach,beforeEach,expect,it,vi} from 'vitest'
import {rememberLoginAppearance,forgetLoginAppearance} from './loginAppearanceCache'
import {useSchoolLoginAppearance} from './useSchoolLoginAppearance'
const mocks=vi.hoisted(()=>({api:vi.fn()}))
vi.mock('../../core/apiClient',()=>({api:(...args:unknown[])=>mocks.api(...args)}))
function View({code='',root=false}:{code?:string;root?:boolean}){const style=useSchoolLoginAppearance(root,code);return <main data-testid="background" style={style??{}}/>}
beforeEach(()=>forgetLoginAppearance())
afterEach(()=>{cleanup();forgetLoginAppearance();vi.restoreAllMocks();mocks.api.mockReset()})
it('loads a saved school cover and remembers the cover when the code field is cleared',async()=>{
 mocks.api.mockResolvedValue({school_code:'RDHS',primary:'#059669',accent:'#10b981',cover_data:'data:image/png;base64,AAAA'})
 const view=render(<View code="RDHS"/>);await waitFor(()=>expect(screen.getByTestId('background').style.backgroundImage).toContain('data:image/png;base64,AAAA'))
 expect(mocks.api.mock.calls[0][0]).toBe('/auth/school-branding?school_code=RDHS');view.rerender(<View code=""/>);expect(screen.getByTestId('background').style.backgroundImage).toContain('data:image')
})
it('uses soft school theme colors when no image is configured and keeps Root separate',async()=>{
 mocks.api.mockResolvedValue({school_code:'RDHS',primary:'#059669',accent:'#10b981',cover_data:''})
 const view=render(<View code="RDHS"/>);await waitFor(()=>expect(mocks.api).toHaveBeenCalled());await act(async()=>{await Promise.resolve()});expect(screen.getByTestId('background').style.backgroundImage).toContain('linear-gradient');expect(screen.getByTestId('background').style.backgroundImage).not.toContain('url')
 mocks.api.mockClear();view.rerender(<View root code="RDHS"/>);expect(screen.getByTestId('background').style.backgroundImage).toBe('');expect(mocks.api).not.toHaveBeenCalled()
})


it('shows a cached school cover on the first render with an empty code while refreshing it',async()=>{
 rememberLoginAppearance('RDHS',{primary:'#059669',accent:'#10b981',cover_data:'data:image/png;base64,AAAA'})
 let resolve!:(value:unknown)=>void;mocks.api.mockReturnValue(new Promise(done=>{resolve=done}))
 render(<View/>);expect(screen.getByTestId('background').style.backgroundImage).toContain('data:image/png;base64,AAAA');await waitFor(()=>expect(mocks.api).toHaveBeenCalledWith('/auth/school-branding?school_code=RDHS',expect.any(Object)))
 await act(async()=>resolve({school_code:'RDHS',primary:'#059669',accent:'#10b981',cover_data:''}));await waitFor(()=>expect(screen.getByTestId('background').style.backgroundImage).not.toContain('data:image'))
})
it('continues to work when browser cover storage is full',async()=>{
 vi.spyOn(Storage.prototype,'setItem').mockImplementation(()=>{throw new Error('Quota exceeded')});mocks.api.mockResolvedValue({school_code:'RDHS',primary:'#059669',accent:'#10b981',cover_data:'data:image/png;base64,AAAA'})
 render(<View code="RDHS"/>);await waitFor(()=>expect(screen.getByTestId('background').style.backgroundImage).toContain('data:image/png;base64,AAAA'));expect(document.cookie).toContain('campusos_login_school=RDHS')
})
