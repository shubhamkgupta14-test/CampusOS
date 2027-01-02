import { apiErrorMessage } from './apiErrorMessage'
import { trackSessionRequest, waitForLogout } from './sessionRequests'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL

if (!API_BASE_URL) throw new Error('VITE_API_BASE_URL is required')

export class ApiError extends Error {
  constructor(public status: number, message: string, public detail?: unknown) { super(message) }
}

type ApiRequestInit = RequestInit & { suppressToast?: boolean }

export async function api<T>(path: string, init: ApiRequestInit = {}): Promise<T> { return request<T>(path,init,false) }
export async function apiBlob(path:string,init:ApiRequestInit={}):Promise<Blob>{return request<Blob>(path,init,true)}
async function request<T>(path:string,init:ApiRequestInit,blob:boolean):Promise<T>{
  const { suppressToast, ...requestInit } = init
  const tracked = trackSessionRequest(path, requestInit.signal)
  try {
    if (['/auth/login', '/auth/root/login', '/auth/mfa/verify'].includes(path)) await waitForLogout()
    tracked.check()
    let response: Response
    try {
      response = await fetch(`${API_BASE_URL}${path}`, {
        ...requestInit,
        signal: tracked.signal,
        credentials: 'include',
        headers: { ...(requestInit.body instanceof FormData ? {} : {'Content-Type':'application/json'}), ...init.headers },
      })
    } catch (error) {
      tracked.check()
      if (requestInit.signal?.aborted || (error instanceof DOMException && error.name === 'AbortError')) throw error
      const message = 'Unable to reach the server. Check your connection and try again.'
      if (!suppressToast) window.dispatchEvent(new CustomEvent('campusos:toast', { detail: { message, tone: 'error' } }))
      throw new ApiError(0, message)
    }
    tracked.check()
    if (!response.ok) {
      const body = await response.json().catch(() => ({}))
      tracked.check()
      const message = apiErrorMessage(body.detail)
      if (!suppressToast) window.dispatchEvent(new CustomEvent('campusos:toast', { detail: { message, tone: 'error' } }))
      throw new ApiError(response.status, message, body.detail)
    }
    if (response.status === 204) return undefined as T
    const body = (blob ? await response.blob() : await response.json()) as T
    tracked.check()
    return body
  } finally { tracked.done() }
}
