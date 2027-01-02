// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, ProtectedRoute } from './AuthContext'
import { AppShell } from './AppShell'
import { can, staffRoles, roleLabel } from './permissions'
import { TeachersPage } from '../modules/users/TeachersPage'
import { FeeStructuresPage } from '../modules/fees/FeeStructuresPage'
import { FeeRegisterPage } from '../modules/fees/FeeRegisterPage'
import { DashboardPage } from '../modules/core_setup/DashboardPage'
import { AccountsPanel } from '../modules/users/AccountsPanel'
import { ProfilePage } from '../modules/profile/ProfilePage'
import type { ReactNode } from 'react'

const mocks = vi.hoisted(() => ({ api: vi.fn(), role: 'GLOBAL_ADMIN', exams: false }))
vi.mock('./apiClient', () => ({ api: (...args: unknown[]) => mocks.api(...args) }))
vi.mock('./ThemeProvider', () => ({ useTheme: () => ({ school: { id: 'school', name: 'Test School', bundle_code: 'BASIC', module_codes: mocks.exams ? ['EXAMS'] : [], theme_config: {} } }) }))
const roles = ['GLOBAL_ADMIN', ...staffRoles]
const session = { id: 'session', name: '2026-27', is_active: true, end_date: '2099-06-30' }
const teacher = { id: 'teacher', full_name: 'Test Teacher', employee_code: 'TEST-T-01', email: 'teacher@example.com', phone: null, subject_ids: ['math'], eligible_class_ids: ['five'], assigned_class_id: null, assigned_section_id: null }
const ledger = { enrollment_id: 'enrollment', student_id: 'student', admission_no: 'TEST-S-01', name: 'Test Student', academic_session_id: session.id, session_name: session.name, class_id: 'five', class_name: '5', section_id: null, section_name: '-', previous_due: '0', session_fees: '150', total_collected: '50', session_due: '100', due: '100', configured: true, monthly_component_id: 'tuition', monthly_amount: '150', months: [], other: [] }
const summary = { today: '2026-12-29', active_session: session, counts: { students: 6, teachers: 1, classes: 1, sections: 1, subjects: 1, admissions: 2 }, setup: [true,true,true,true,true], fees_enabled: true, fees: { annual: { collected: '50', due: '100' }, monthly: { collected: '50', due: '100' } }, attendance: { PRESENT: 3, ABSENT: 1, LATE: 1, HALFDAY: 0, UNMARKED: 1 }, events: [{ date: '2026-12-30', title: 'School Sports Day' }], top_students: [], recent_absent_count: 4, today_collected: '50', admission_counts: { ENQUIRY: 2, APPLIED: 1, APPROVED: 1 }, recent_admissions: [{ id: 'admission', name: 'Recent Applicant', status: 'ENQUIRY' }], groups: [{ class_id: 'five', class_name: '5', section_id: null, section_name: null }] }
beforeEach(() => {
 mocks.role = 'GLOBAL_ADMIN'; mocks.exams = false; mocks.api.mockReset()
 mocks.api.mockImplementation((path: string) => Promise.resolve(
  path === '/auth/me' ? { id: 'account', school_id: 'school', full_name: 'Staff User', email: 'staff@example.com', role: mocks.role } :
  path === '/profile' ? { id: 'account', full_name: 'Staff User', email: 'staff@example.com', role: mocks.role, mfa_enabled: false, mfa_skipped: false } :
  path === '/school/dashboard' ? summary : path === '/school/setup/sessions' ? [session] : path === '/school/setup/classes' ? [{ id: 'five', name: '5' }] : path === '/school/setup/subjects' ? [{ id: 'math', name: 'Math' }] : path === '/school/teachers' ? [teacher] :
  path.startsWith('/school/fees/register') ? [ledger] : path.startsWith('/school/fees/lookup') ? { student_id: 'student', admission_no: ledger.admission_no, name: ledger.name, history: [ledger], payments: [] } :
  path === '/users' ? { users: [{ id: 'viewer', full_name: 'Read Only User', email: 'viewer@example.com', role: 'VIEWER', is_active: true }], slots: staffRoles.map((role) => ({ role, used: role === 'VIEWER' ? 1 : 0, limit: 1 })) } : [],
 ))
})
afterEach(cleanup)
function view(content: ReactNode, path = '/dashboard') { return render(<MemoryRouter initialEntries={[path]}><AuthProvider><ProtectedRoute role="GLOBAL_ADMIN">{content}</ProtectedRoute></AuthProvider></MemoryRouter>) }

describe('Basic RBAC shared shell', () => {
 it.each(roles)('shows only the permitted sidebar links for %s', async (role) => {
  mocks.role = role; view(<AppShell />)
  await screen.findByRole('button', { name: 'Open profile menu' })
  await screen.findByRole('link',{name:'Dashboard'})
  const expected: Record<string, string[]> = {
   GLOBAL_ADMIN: ['Events & Holidays','Dashboard','Sessions','Classes','Promotion / Rollover','Subjects','Teachers','Admissions','Attendance','Fees','Students','Timetable','Settings'],
   CLASS_TEACHER: ['Teachers','Fees','Events & Holidays','Dashboard','Sessions','Classes','Subjects','Attendance','Students','Timetable'],
   OFFICE_CLERK: ['Fees','Events & Holidays','Dashboard','Sessions','Classes','Subjects','Teachers','Admissions','Students'],
   FEE_COLLECTOR: ['Events & Holidays','Dashboard','Sessions','Classes','Fees','Students'],
   ACADEMIC_CONTROLLER: ['Fees','Events & Holidays','Dashboard','Sessions','Classes','Promotion / Rollover','Subjects','Teachers','Attendance','Students','Timetable'],
   VIEWER: ['Events & Holidays','Dashboard','Sessions','Classes','Subjects','Teachers','Admissions','Attendance','Fees','Students','Timetable'],
  }
  const permitted = expected[role].filter(label => label !== 'Sessions' || ['GLOBAL_ADMIN','ACADEMIC_CONTROLLER'].includes(role))
  if(role==='GLOBAL_ADMIN') permitted.push('Data Migration','Data Explorer','Audit Logs')
  if(roles.includes(role))permitted.push('Documents & Certificates')
  const ordered=['Dashboard','Sessions','Classes','Subjects','Timetable','Admissions','Students','Teachers','Promotion / Rollover','Documents & Certificates','Attendance','Events & Holidays','Fees','Settings','Data Migration','Data Explorer','Audit Logs']
  expect(screen.getAllByRole('link').map((link) => link.textContent)).toEqual(ordered.filter(label=>permitted.includes(label)))
 })
 it.each(staffRoles)('blocks direct Settings navigation for %s', async (role) => {
  mocks.role=role; view(<button>Manage Users</button>,'/settings')
  await screen.findByText('Access denied')
  expect(screen.queryByRole('button',{name:'Manage Users'})).toBeNull()
 })
 it.each(staffRoles)('blocks direct Data Migration navigation for %s',async role=>{mocks.role=role;view(<button>Import records</button>,'/data-migration');await screen.findByText('Access denied');expect(screen.queryByRole('button',{name:'Import records'})).toBeNull()})
 it('grants no permissions to unknown roles and no writes to Viewer', () => {
  for (const resource of ['settings','users','admissions','teachers','students','student_profile','documents','fee_collection','fee_structures','timetable','promotion','attendance','sessions','classes','subjects','student_academics']) {
   expect(can('CUSTOM_ADMIN',resource,true)).toBe(false)
   expect(can('VIEWER',resource,true)).toBe(false)
  }
 })
})

describe('role-specific actions and dashboards', () => {
 it('keeps Viewer account identity read-only while allowing own password maintenance', async () => {
  mocks.role='VIEWER'; view(<ProfilePage />,'/profile')
  await screen.findByText('Your school administrator manages these account details.')
  expect(screen.queryByRole('button',{name:'Save details'})).toBeNull()
  expect((screen.getByDisplayValue('Staff User') as HTMLInputElement).disabled).toBe(true)
  fireEvent.click(screen.getByRole('button',{name:'Password'}))
  expect(screen.getByRole('button',{name:'Update password'})).toBeTruthy()
 })
 it.each(['GLOBAL_ADMIN','OFFICE_CLERK','ACADEMIC_CONTROLLER','VIEWER'])('gates teacher actions for %s', async (role) => {
  mocks.role=role; view(<TeachersPage />,'/teachers')
  await screen.findByText('Test Teacher')
  const editable=['GLOBAL_ADMIN','OFFICE_CLERK'].includes(role)
  expect(!!screen.queryByRole('button',{name:'Add teacher'})).toBe(editable)
  expect(!!screen.queryByRole('button',{name:'Edit record'})).toBe(editable)
  expect(!!screen.queryByRole('button',{name:'Delete record'})).toBe(role==='GLOBAL_ADMIN')
  if(role==='OFFICE_CLERK') {
   fireEvent.click(screen.getByRole('button',{name:'Add teacher'}))
   expect(screen.queryByText('Teaching eligibility')).toBeNull()
  }
 })
 it.each(['FEE_COLLECTOR','VIEWER'])('makes fee structures read-only for %s', async (role) => {
  mocks.role=role; view(<FeeStructuresPage />,'/fees/structures')
  await screen.findByText('No records yet.')
  expect(screen.queryByRole('button',{name:'Add component'})).toBeNull()
  expect(screen.queryByRole('button',{name:'Edit record'})).toBeNull()
 })
 it('allows Viewer fee history without collection fields or payment actions', async () => {
  mocks.role='VIEWER'; view(<FeeRegisterPage />,'/fees')
  await screen.findByText('Test Student')
  expect(screen.queryByRole('button',{name:'Collect Fees'})).toBeNull()
  fireEvent.click(screen.getByText('Test Student'))
  await screen.findByText('All-session fee history')
  expect(screen.queryByText('Monthly tuition amount')).toBeNull()
  expect(screen.queryByRole('button',{name:'Save payment'})).toBeNull()
 })
 it.each(roles)('renders the dashboard intended for %s', async (role) => {
  mocks.role=role; view(<DashboardPage />)
  if(['GLOBAL_ADMIN','VIEWER'].includes(role)) {
   await screen.findByText('Fees collected & due')
   expect(screen.getByText('Enrolled students')).toBeTruthy()
  } else {
   await screen.findByRole('heading',{name:`${roleLabel(role)} dashboard`})
   expect(screen.queryByText('Fees collected & due')).toBeNull()
   if(role==='CLASS_TEACHER') expect(screen.getByRole('link',{name:'Class 5 / -'}).getAttribute('href')).toBe('/attendance?class=five')
   if(role==='OFFICE_CLERK') expect(screen.getByRole('link',{name:'Enroll student'})).toBeTruthy()
   if(role==='FEE_COLLECTOR') expect(screen.getByRole('button',{name:'Collect Fees'})).toBeTruthy()
   if(role==='ACADEMIC_CONTROLLER') expect(screen.getByRole('link',{name:'Promotion / Rollover'})).toBeTruthy()
  }
  expect(screen.getByRole('heading',{name:'Academic event calendar'})).toBeTruthy()
  expect(screen.getByText('School Sports Day')).toBeTruthy()
  if(role==='FEE_COLLECTOR') expect(screen.getByRole('heading',{name:'Session fees'}).closest('section')?.parentElement).toBe(screen.getByRole('heading',{name:'Academic event calendar'}).closest('section')?.parentElement)
 })
 it('shows role slots and prevents creating a second Viewer or assigning Global Admin', async () => {
  view(<AccountsPanel />,'/settings')
  await screen.findByText('Read Only User')
  const viewerHeading=screen.getByRole('heading',{name:'Viewer'})
  expect((within(viewerHeading.parentElement!.parentElement!).getByRole('button',{name:'Create'}) as HTMLButtonElement).disabled).toBe(true)
  expect(screen.getAllByText('0/1')).toHaveLength(4)
  fireEvent.click(screen.getByRole('button',{name:'Edit record'}))
  expect(screen.queryByRole('combobox',{name:'Staff role'})).toBeNull()
  expect(screen.getByText('Role is fixed after creation.')).toBeTruthy()
  expect(screen.queryByRole('option',{name:/Global Admin/})).toBeNull()
  fireEvent.click(screen.getByRole('checkbox',{name:'Account active'}))
  fireEvent.click(screen.getByRole('button',{name:'Save user'}))
  fireEvent.click(screen.getByRole('button',{name:'Save changes'}))
  await waitFor(() => expect(mocks.api.mock.calls.some(([path,options]) => path==='/users/viewer' && JSON.parse(options.body).is_active===false && JSON.parse(options.body).role==='VIEWER')).toBe(true))
 })
})
