// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

beforeEach(() => { vi.resetModules(); vi.stubEnv('VITE_API_BASE_URL', '/api'); vi.stubGlobal('fetch', vi.fn()) })
afterEach(() => { vi.unstubAllGlobals(); vi.unstubAllEnvs() })

describe('request error feedback', () => {
  it('cancels stale private requests on logout without error toasts or new fetches', async () => {
    const { api } = await import('./apiClient')
    const { closeSessionRequests, openSessionRequests } = await import('./sessionRequests')
    let resolve!: (response: Response) => void
    vi.mocked(fetch).mockImplementation(() => new Promise<Response>((done) => { resolve=done }))
    const listener=vi.fn(); window.addEventListener('campusos:toast',listener)
    try {
      const request=api('/school/dashboard').catch((error: unknown) => error)
      const signal=vi.mocked(fetch).mock.calls[0][1]?.signal as AbortSignal
      closeSessionRequests()
      expect(signal.aborted).toBe(true)
      resolve(new Response(JSON.stringify({detail:'Authentication required'}),{status:401}))
      expect((await request as DOMException).name).toBe('AbortError')
      await expect(api('/school/settings')).rejects.toMatchObject({name:'AbortError'})
      expect(fetch).toHaveBeenCalledOnce()
      expect(listener).not.toHaveBeenCalled()
      openSessionRequests()
      vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({name:'New school'})))
      expect(await api('/school/settings')).toEqual({name:'New school'})
    } finally { window.removeEventListener('campusos:toast',listener) }
  })
  it('waits for cookie clearing before sending another sign-in request', async () => {
    const { api } = await import('./apiClient')
    const { trackLogout } = await import('./sessionRequests')
    let finish!: () => void
    trackLogout(new Promise<void>((done) => { finish=done }))
    vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({access_token:'test'})))
    const request=api('/auth/login',{method:'POST'})
    expect(fetch).not.toHaveBeenCalled()
    finish()
    expect(await request).toEqual({access_token:'test'})
    expect(fetch).toHaveBeenCalledOnce()
  })
  it('turns structured validation details into one text toast', async () => {
    const { api } = await import('./apiClient')
    vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({ detail: [{ loc: ['body', 'profile', 'aadhaar'], msg: 'Field required' }] }), { status: 422 }))
    const listener = vi.fn()
    window.addEventListener('campusos:toast', listener)
    try {
      await expect(api('/school/students')).rejects.toThrow('profile → aadhaar: Field required')
      expect(listener).toHaveBeenCalledOnce()
      expect((listener.mock.calls[0][0] as CustomEvent).detail.message).toBe('profile → aadhaar: Field required')
    } finally { window.removeEventListener('campusos:toast', listener) }
  })
  it('shows a network error and respects silent authentication/cancelled requests', async () => {
    const { api } = await import('./apiClient')
    vi.mocked(fetch).mockRejectedValue(new TypeError('Failed to fetch'))
    const listener = vi.fn()
    window.addEventListener('campusos:toast', listener)
    try {
      await expect(api('/school/timetable')).rejects.toThrow('Unable to reach the server')
      expect(listener).toHaveBeenCalledOnce()
      listener.mockClear()
      await expect(api('/auth/me', { suppressToast: true })).rejects.toThrow()
      const controller = new AbortController(); controller.abort()
      await expect(api('/school/settings', { signal: controller.signal })).rejects.toThrow()
      expect(listener).not.toHaveBeenCalled()
    } finally { window.removeEventListener('campusos:toast', listener) }
  })
})


it('preserves pending fee details without dispatching a toast when suppressed',async()=>{
 const {api,ApiError}=await import('./apiClient')
 const {openSessionRequests}=await import('./sessionRequests')
 openSessionRequests();const detail={code:'NO_DUES_PENDING_FEES',message:'Pending fees',total_due:'45.00',sessions:[]}
 vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({detail}),{status:409,headers:{'Content-Type':'application/json'}}))
 const listener=vi.fn();window.addEventListener('campusos:toast',listener)
 try{
  const error=await api('/school/certificates',{method:'POST',body:'{}',suppressToast:true}).catch(error=>error)
  expect(error).toBeInstanceOf(ApiError);if(!(error instanceof ApiError))throw new Error('Expected structured API error');expect(error.status).toBe(409);expect(error.detail).toEqual(detail);expect(listener).not.toHaveBeenCalled()
 }finally{window.removeEventListener('campusos:toast',listener)}
})
