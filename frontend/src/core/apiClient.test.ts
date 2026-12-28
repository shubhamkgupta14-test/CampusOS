// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

beforeEach(() => { vi.resetModules(); vi.stubEnv('VITE_API_BASE_URL', '/api'); vi.stubGlobal('fetch', vi.fn()) })
afterEach(() => { vi.unstubAllGlobals(); vi.unstubAllEnvs() })

describe('request error feedback', () => {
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
