// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import type { User } from './AuthContext'
import { AppShell } from './AppShell'
import { ThemeProvider, themes, type SchoolBranding } from './ThemeProvider'
import { SettingsPage } from '../modules/school_settings/SettingsPage'

const mocks = vi.hoisted(() => ({ user: null as User | null, api: vi.fn() }))
vi.mock('./AuthContext', () => ({ useAuth: () => ({ user: mocks.user, logout: vi.fn() }) }))
vi.mock('./apiClient', () => ({ api: (...args: unknown[]) => mocks.api(...args) }))

const admin: User = { id: 'admin', school_id: 'rdhs', email: 'admin@rdhs.com', full_name: 'School Admin', role: 'GLOBAL_ADMIN' }
const school: SchoolBranding = { id: 'rdhs', name: 'R D H S School', school_code: 'RDHS', theme_config: { preset: 'emerald' } }
function View({ settings = false, root = false }: { settings?: boolean; root?: boolean }) {
  return <MemoryRouter initialEntries={[settings ? '/settings' : root ? '/root/dashboard' : '/dashboard']}><ThemeProvider><AppShell root={root} />{settings && <SettingsPage />}</ThemeProvider></MemoryRouter>
}
function primary() { return document.documentElement.style.getPropertyValue('--color-primary') }
function deferred<T>() {
  let resolve!: (value: T) => void
  const promise = new Promise<T>((done) => { resolve = done })
  return { promise, resolve }
}
beforeEach(() => { mocks.user = null; mocks.api.mockReset() })
afterEach(cleanup)

describe('authenticated school branding', () => {
  it('loads the Root-selected theme after sign-in and again after a refresh', async () => {
    mocks.api.mockResolvedValue(school)
    const view = render(<View />)
    expect(mocks.api).not.toHaveBeenCalled()
    mocks.user = admin
    view.rerender(<View />)
    await waitFor(() => expect(primary()).toBe(themes.emerald.primary))
    expect(screen.getAllByText(school.name)).toHaveLength(1)
    expect(document.title).toBe(`Dashboard | ${school.name}`)
    expect(mocks.api).toHaveBeenCalledTimes(1)
    view.unmount()
    render(<View />)
    await waitFor(() => expect(primary()).toBe(themes.emerald.primary))
    expect(mocks.api).toHaveBeenCalledTimes(2)
  })

  it('saves name and theme once, updates the shell, and reloads saved branding', async () => {
    mocks.user = admin
    let stored = school
    mocks.api.mockImplementation((_path: string, options?: RequestInit) => {
      if (options?.method === 'PATCH') {
        const payload = JSON.parse(options.body as string)
        stored = { ...school, name: payload.name, theme_config: { preset: payload.theme_preset } }
      }
      return Promise.resolve(stored)
    })
    const view = render(<View settings />)
    const input = await screen.findByDisplayValue(school.name)
    fireEvent.change(input, { target: { value: 'RDHS Academy' } })
    fireEvent.click(screen.getByRole('button', { name: 'Theme & appearance' }))
    fireEvent.click(screen.getByRole('button', { name: 'Royal Indigo' }))
    expect(primary()).toBe(themes.emerald.primary)
    fireEvent.click(screen.getByRole('button', { name: 'Save changes' }))
    await screen.findByText('Changes saved')
    expect(primary()).toBe(themes.royal_indigo.primary)
    expect(document.title).toBe('Settings | RDHS Academy')
    expect(screen.getAllByText('RDHS Academy')).toHaveLength(1)
    expect(mocks.api).toHaveBeenCalledTimes(2)
    expect(mocks.api).toHaveBeenLastCalledWith('/school/settings', { method: 'PATCH', body: JSON.stringify({ name: 'RDHS Academy', board_type:'',address:'',affiliation_no:'',email:null,phone:'',website:'',logo_data:'',login_cover_data:'',school_code:'RDHS', theme_preset: 'royal_indigo' }), suppressToast: true })
    view.unmount()
    render(<View />)
    await waitFor(() => expect(document.title).toBe('Dashboard | RDHS Academy'))
    expect(primary()).toBe(themes.royal_indigo.primary)
  })

  it('ignores the previous school response and clears branding on logout and Root login', async () => {
    const first = deferred<SchoolBranding>()
    const second = deferred<SchoolBranding>()
    mocks.api.mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise)
    mocks.user = admin
    const view = render(<View />)
    const firstSignal = mocks.api.mock.calls[0][1].signal as AbortSignal
    mocks.user = { ...admin, id: 'second-admin', school_id: 'second-school' }
    view.rerender(<View />)
    expect(firstSignal.aborted).toBe(true)
    await act(async () => second.resolve({ ...school, id: 'second-school', name: 'Second School', theme_config: { preset: 'sunset_amber' } }))
    await act(async () => first.resolve(school))
    expect(document.title).toBe('Dashboard | Second School')
    expect(primary()).toBe(themes.sunset_amber.primary)
    expect(screen.queryByText(school.name)).toBeNull()
    mocks.user = null
    view.rerender(<View />)
    expect(primary()).toBe(themes.ocean_blue.primary)
    expect(screen.queryByText('Second School')).toBeNull()
    mocks.user = { ...admin, id: 'root', school_id: null, role: 'ROOT' }
    view.rerender(<View root />)
    expect(document.title).toBe('Dashboard | CampusOS')
    expect(primary()).toBe(themes.ocean_blue.primary)
    expect(mocks.api).toHaveBeenCalledTimes(2)
  })

  it('keeps saved branding when a settings update fails', async () => {
    mocks.user = admin
    mocks.api.mockResolvedValueOnce(school).mockRejectedValueOnce(new Error('Save failed'))
    render(<View settings />)
    await screen.findByDisplayValue(school.name)
    fireEvent.click(screen.getByRole('button', { name: 'Theme & appearance' }))
    fireEvent.click(screen.getByRole('button', { name: 'Royal Indigo' }))
    fireEvent.click(screen.getByRole('button', { name: 'Save changes' }))
    await waitFor(() => expect((screen.getByRole('button', { name: 'Save changes' }) as HTMLButtonElement).disabled).toBe(false))
    expect(primary()).toBe(themes.emerald.primary)
    expect(document.title).toBe(`Settings | ${school.name}`)
    expect(screen.queryByText('Changes saved')).toBeNull()
  })
})


it('requires confirmation before removing the school logo',async()=>{
 mocks.user=admin;mocks.api.mockResolvedValue({...school,theme_config:{preset:'emerald',logo_data:'data:image/png;base64,test'}})
 render(<View settings/>);await screen.findByAltText('School logo preview');fireEvent.click(screen.getByRole('button',{name:'Remove logo'}));expect(screen.getByRole('dialog',{name:'Remove school logo?'})).toBeTruthy();fireEvent.click(screen.getByRole('button',{name:'Cancel'}));expect(screen.getByAltText('School logo preview')).toBeTruthy()
 fireEvent.click(screen.getByRole('button',{name:'Remove logo'}));fireEvent.click(screen.getByRole('button',{name:'Confirm removal'}));expect(screen.queryByAltText('School logo preview')).toBeNull();expect(mocks.api.mock.calls.some(([,o])=>o?.method==='PATCH')).toBe(false)
})
