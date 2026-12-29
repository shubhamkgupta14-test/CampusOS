// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { RootLoginPage, SchoolLoginPage } from './LoginPages'
import { InvitationPage } from './InvitationPage'
import { AccountsPanel } from '../users/AccountsPanel'
import { developmentPassword } from './publicConfig'

const mocks = vi.hoisted(() => ({ api: vi.fn() }))
vi.mock('../../core/apiClient', () => ({ api: (...args: unknown[]) => mocks.api(...args) }))
vi.mock('../../core/AuthContext', () => ({ useAuth: () => ({ login: vi.fn() }) }))
const config = { app_env: 'development', dev_auto_prefill_password: true, dev_fixed_password: 'Development-test-password', show_root_login_link: true }
beforeEach(() => {
 vi.stubEnv('VITE_APP_ENV','development'); vi.stubEnv('VITE_DEV_AUTO_PREFILL_PASSWORD','true'); vi.stubEnv('VITE_SHOW_ROOT_LOGIN_LINK','true')
 mocks.api.mockReset()
 mocks.api.mockImplementation((path: string) => Promise.resolve(path==='/config/public' ? config : { users:[], slots:[{role:'CLASS_TEACHER',used:0,limit:1}] }))
})
afterEach(() => { cleanup(); vi.unstubAllEnvs() })

describe('development-only password prefill', () => {
 it.each(['development','test','production'])('requires development on both ends with frontend %s', (frontend) => {
  vi.stubEnv('VITE_APP_ENV', frontend)
  for(const backend of ['development','test','production']) expect(developmentPassword({...config,app_env:backend})).toBe(frontend==='development' && backend==='development' ? config.dev_fixed_password : '')
 })
 it('respects explicit disabled prefill flags', () => {
  expect(developmentPassword({...config,dev_auto_prefill_password:false})).toBe('')
  vi.stubEnv('VITE_DEV_AUTO_PREFILL_PASSWORD','false')
  expect(developmentPassword(config)).toBe('')
 })
 it('prefills Root email/password and School password only after development confirmation', async () => {
  const view=render(<MemoryRouter><RootLoginPage /></MemoryRouter>)
  await waitFor(() => expect((screen.getByLabelText('Password') as HTMLInputElement).value).toBe(config.dev_fixed_password))
  expect((screen.getByLabelText('Email') as HTMLInputElement).value).toBe('root@campusos.dev')
  view.unmount()
  render(<MemoryRouter><SchoolLoginPage /></MemoryRouter>)
  await waitFor(() => expect((screen.getByLabelText('Password') as HTMLInputElement).value).toBe(config.dev_fixed_password))
  expect(screen.getByRole('link',{name:'Root Console'})).toBeTruthy()
 })
 it.each(['test','production'])('keeps credentials empty and Root link hidden in frontend %s', async (mode) => {
  vi.stubEnv('VITE_APP_ENV',mode)
  const view=render(<MemoryRouter><RootLoginPage /></MemoryRouter>)
  await waitFor(() => expect(mocks.api).toHaveBeenCalledWith('/config/public',{suppressToast:true}))
  expect((screen.getByLabelText('Password') as HTMLInputElement).value).toBe('')
  expect((screen.getByLabelText('Email') as HTMLInputElement).value).toBe('')
  view.unmount()
  render(<MemoryRouter><SchoolLoginPage /></MemoryRouter>)
  await waitFor(() => expect(mocks.api).toHaveBeenCalledTimes(2))
  expect((screen.getByLabelText('Password') as HTMLInputElement).value).toBe('')
  expect(screen.queryByRole('link',{name:'Root Console'})).toBeNull()
 })
 it.each(['development','test','production'])('prefills a new staff password only in %s development mode', async (mode) => {
  vi.stubEnv('VITE_APP_ENV',mode)
  render(<AccountsPanel />)
  await screen.findByText('0/1')
  fireEvent.click(screen.getByRole('button',{name:'Create'}))
  await waitFor(() => expect((screen.getByLabelText('Temporary password') as HTMLInputElement).value).toBe(mode==='development' ? config.dev_fixed_password : ''))
 })
 it('never prefills the optional password reset while editing a staff account', async () => {
  mocks.api.mockImplementation((path: string) => Promise.resolve(path==='/config/public' ? config : { users:[{id:'staff',full_name:'Existing Staff',email:'staff@example.com',role:'CLASS_TEACHER',is_active:true}],slots:[{role:'CLASS_TEACHER',used:1,limit:1}] }))
  render(<AccountsPanel />)
  await screen.findByText('Existing Staff')
  fireEvent.click(screen.getByRole('button',{name:'Edit record'}))
  expect((screen.getByLabelText('New temporary password (optional)') as HTMLInputElement).value).toBe('')
 })
 it.each(['development','test','production'])('applies the same rule to invitation confirmation in %s', async (mode) => {
  vi.stubEnv('VITE_APP_ENV',mode)
  render(<MemoryRouter><InvitationPage /></MemoryRouter>)
  await waitFor(() => expect(mocks.api).toHaveBeenCalledWith('/config/public',{suppressToast:true}))
  const expected=mode==='development' ? config.dev_fixed_password : ''
  await waitFor(() => expect((screen.getByLabelText('Password') as HTMLInputElement).value).toBe(expected))
  expect((screen.getByLabelText('Confirm password') as HTMLInputElement).value).toBe(expected)
 })
})
