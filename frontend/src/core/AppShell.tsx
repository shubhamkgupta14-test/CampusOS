import { BookOpen, Building2, CalendarDays, GraduationCap, LayoutDashboard, LogOut, Palette, School, Settings, ShieldCheck, Users } from 'lucide-react'
import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from './AuthContext'

const schoolNav = [
  ['/dashboard', 'Dashboard', LayoutDashboard], ['/sessions', 'Sessions', CalendarDays], ['/classes', 'Classes', School],
  ['/sections', 'Sections', Building2], ['/subjects', 'Subjects', BookOpen], ['/teachers', 'Teachers', Users],
  ['/admissions', 'Admissions', GraduationCap], ['/students', 'Students', Users], ['/settings', 'Settings', Settings],
] as const
const rootNav = [['/root/dashboard', 'Dashboard', LayoutDashboard], ['/root/schools', 'Schools', School], ['/root/schools/manage', 'Lifecycle', ShieldCheck]] as const

export function AppShell({ root = false }: { root?: boolean }) {
  const { user, logout } = useAuth(); const links = root ? rootNav : schoolNav
  return <div className="min-h-screen md:pl-[240px]"><aside className="fixed inset-y-0 left-0 z-30 hidden w-[240px] flex-col text-white md:flex" style={{ background: 'var(--color-sidebar-bg)' }}><div className="flex h-14 items-center gap-2 border-b border-white/10 px-5 font-semibold"><Palette size={18} /> CampusOS</div><nav className="flex-1 space-y-1 p-3">{links.map(([to, label, Icon]) => <NavLink key={to} to={to} className={({ isActive }) => `flex h-9 items-center gap-3 rounded-lg px-3 text-sm transition ${isActive ? 'bg-white/15 text-white' : 'text-slate-300 hover:bg-white/10 hover:text-white'}`}><Icon size={17} />{label}</NavLink>)}</nav></aside><header className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-slate-200 bg-white px-5"><div className="text-sm font-medium text-slate-500">{root ? 'Root Console' : 'School Administration'}</div><div className="flex items-center gap-3"><span className="hidden text-sm text-slate-600 sm:block">{user?.full_name}</span><button onClick={logout} title="Sign out" className="rounded-lg p-2 text-slate-500 hover:bg-slate-100"><LogOut size={17} /></button></div></header><main className="p-4 md:p-5"><Outlet /></main></div>
}
