// @vitest-environment jsdom
import { useEffect } from 'react'
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider, ProtectedRoute, useAuth } from './AuthContext'
import { api } from './apiClient'
import { openSessionRequests } from './sessionRequests'

const user={id:'user',school_id:'school',role:'GLOBAL_ADMIN',full_name:'Admin',email:'admin@example.com'}
function deferred<T>() { let resolve!: (value: T) => void; const promise=new Promise<T>((done) => {resolve=done}); return {promise,resolve} }
function PrivatePage() {
 const {logout}=useAuth()
 useEffect(() => { void api('/school/dashboard').catch(() => undefined) },[])
 return <><p>Private school page</p><button onClick={logout}>Log out</button></>
}
function Controls() { const {user,logout,login,loading}=useAuth(); return <><p>{user ? 'Authenticated' : 'Signed out'}</p><p>{loading ? 'Checking account' : 'Ready'}</p><button onClick={logout}>Log out</button><button onClick={() => void login().catch(() => undefined)}>Finish sign in</button></> }
beforeEach(() => { openSessionRequests(); vi.stubGlobal('fetch',vi.fn()) })
afterEach(() => { cleanup(); vi.unstubAllGlobals() })
describe('logout lifecycle', () => {
 it('finishes a new login without waiting for an obsolete initial account request', async () => {
  const initial=deferred<Response>()
  vi.mocked(fetch).mockReturnValueOnce(initial.promise).mockResolvedValue(new Response(JSON.stringify(user)))
  render(<MemoryRouter><AuthProvider><Controls /></AuthProvider></MemoryRouter>)
  fireEvent.click(screen.getByRole('button',{name:'Finish sign in'}))
  await screen.findByText('Authenticated')
  expect(screen.getByText('Ready')).toBeTruthy()
  await act(async () => initial.resolve(new Response(JSON.stringify({detail:'Expired'}),{status:401})))
  expect(screen.getByText('Authenticated')).toBeTruthy()
 })
 it('unmounts private pages and cancels their requests before the logout response arrives', async () => {
  const logout=deferred<Response>(), dashboard=deferred<Response>()
  vi.mocked(fetch).mockImplementation((url) => String(url).endsWith('/auth/me') ? Promise.resolve(new Response(JSON.stringify(user))) : String(url).endsWith('/auth/logout') ? logout.promise : dashboard.promise)
  render(<MemoryRouter initialEntries={['/dashboard']}><AuthProvider><Routes><Route path="/dashboard" element={<ProtectedRoute role="GLOBAL_ADMIN"><PrivatePage /></ProtectedRoute>} /><Route path="/login" element={<p>Sign in page</p>} /></Routes></AuthProvider></MemoryRouter>)
  await screen.findByText('Private school page')
  fireEvent.click(screen.getByRole('button',{name:'Log out'}))
  await screen.findByText('Sign in page')
  expect(screen.queryByText('Private school page')).toBeNull()
  const request=vi.mocked(fetch).mock.calls.find(([url]) => String(url).endsWith('/school/dashboard'))!
  expect((request[1]?.signal as AbortSignal).aborted).toBe(true)
  await act(async () => { dashboard.resolve(new Response('{}')); logout.resolve(new Response(null,{status:204})) })
  expect(vi.mocked(fetch).mock.calls.filter(([url]) => String(url).endsWith('/auth/logout'))).toHaveLength(1)
 })
 it('ignores a late authentication response after logout and only sends logout once', async () => {
  const me=deferred<Response>(), logout=deferred<Response>()
  vi.mocked(fetch).mockImplementation((url) => String(url).endsWith('/auth/me') ? me.promise : logout.promise)
  render(<MemoryRouter><AuthProvider><Controls /></AuthProvider></MemoryRouter>)
  fireEvent.click(screen.getByRole('button',{name:'Log out'})); fireEvent.click(screen.getByRole('button',{name:'Log out'}))
  await act(async () => { me.resolve(new Response(JSON.stringify(user))); logout.resolve(new Response(null,{status:204})) })
  await waitFor(() => expect(screen.getByText('Signed out')).toBeTruthy())
  expect(screen.queryByText('Authenticated')).toBeNull()
  expect(vi.mocked(fetch).mock.calls.filter(([url]) => String(url).endsWith('/auth/logout'))).toHaveLength(1)
 })
})
