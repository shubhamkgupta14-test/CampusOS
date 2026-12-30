// @vitest-environment jsdom
import { act, cleanup, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, ProtectedRoute } from '../../core/AuthContext'
import { AppShell } from '../../core/AppShell'
import { DashboardPage } from '../../modules/core_setup/DashboardPage'
import { RowSetupPage } from '../../modules/core_setup/RowSetupPage'

const mocks=vi.hoisted(()=>({api:vi.fn()}))
vi.mock('../../core/apiClient',()=>({api:(...args:unknown[])=>mocks.api(...args)}))
vi.mock('../../core/ThemeProvider',()=>({useTheme:()=>({school:{name:'Test School',theme_config:{},module_codes:[]}})}))
afterEach(()=>{cleanup();mocks.api.mockReset()})

it('preserves the shell while authentication and dashboard requests are pending',async()=>{
 let authenticate!:(value:unknown)=>void
 const auth=new Promise(resolve=>{authenticate=resolve})
 mocks.api.mockImplementation((path:string)=>path==='/auth/me'?auth:new Promise(()=>undefined))
 render(<MemoryRouter initialEntries={['/dashboard']}><AuthProvider><Routes><Route element={<ProtectedRoute role="GLOBAL_ADMIN"><AppShell/></ProtectedRoute>}><Route path="/dashboard" element={<DashboardPage/>}/></Route></Routes></AuthProvider></MemoryRouter>)
 const header=screen.getByRole('banner'),sidebar=screen.getByRole('complementary'),main=screen.getByRole('main')
 expect(main.contains(screen.getByRole('status',{name:'Loading dashboard'}))).toBe(true)
 expect(mocks.api.mock.calls.some(([path])=>path==='/school/dashboard')).toBe(false)
 await act(async()=>authenticate({id:'admin',school_id:'school',role:'GLOBAL_ADMIN',full_name:'Admin',email:'admin@example.com'}))
 await waitFor(()=>expect(mocks.api.mock.calls.some(([path])=>path==='/school/dashboard')).toBe(true))
 expect(screen.getByRole('banner')).toBe(header)
 expect(screen.getByRole('complementary')).toBe(sidebar)
 expect(screen.getByRole('main').contains(screen.getByRole('status',{name:'Loading dashboard'}))).toBe(true)
 expect(sidebar.querySelector('[aria-busy="true"]')).toBeNull()
})

it('shows a subjects table skeleton rather than an empty table before its response',async()=>{
 let complete!:(value:unknown)=>void
 const request=new Promise(resolve=>{complete=resolve})
 mocks.api.mockImplementation((path:string)=>path==='/auth/me'?Promise.resolve({id:'admin',school_id:'school',role:'GLOBAL_ADMIN',full_name:'Admin',email:'admin@example.com'}):request)
 render(<MemoryRouter initialEntries={['/subjects']}><AuthProvider><ProtectedRoute role="GLOBAL_ADMIN"><RowSetupPage resource="subjects"/></ProtectedRoute></AuthProvider></MemoryRouter>)
 await screen.findByRole('status',{name:'Loading subjects'})
 expect(screen.queryByText('No records yet.')).toBeNull()
 expect(screen.queryByRole('button',{name:'Add subject'})).toBeNull()
 await act(async()=>complete([]))
 await screen.findByText('No records yet.')
 expect(screen.queryByRole('status',{name:'Loading subjects'})).toBeNull()
})
