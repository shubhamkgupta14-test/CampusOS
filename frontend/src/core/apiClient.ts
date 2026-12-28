import { apiErrorMessage } from './apiErrorMessage'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL

if (!API_BASE_URL) throw new Error('VITE_API_BASE_URL is required')

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message) }
}

type ApiRequestInit = RequestInit & { suppressToast?: boolean }

export async function api<T>(path: string, init: ApiRequestInit = {}): Promise<T> {
  const { suppressToast, ...requestInit } = init
  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...requestInit,
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', ...init.headers },
    })
  } catch (error) {
    if (requestInit.signal?.aborted || (error instanceof DOMException && error.name === 'AbortError')) throw error
    const message = 'Unable to reach the server. Check your connection and try again.'
    if (!suppressToast) window.dispatchEvent(new CustomEvent('campusos:toast', { detail: { message, tone: 'error' } }))
    throw new ApiError(0, message)
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    const message = apiErrorMessage(body.detail)
    if (!suppressToast) window.dispatchEvent(new CustomEvent('campusos:toast', { detail: { message, tone: 'error' } }))
    throw new ApiError(response.status, message)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}
