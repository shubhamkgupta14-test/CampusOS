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
  const initials = user?.full_name.split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join('').toUpperCase() || 'U'
  const roleLabel = user?.role === 'ROOT' ? 'Platform owner' : 'Global admin'
  return <div className="min-h-screen md:pl-[240px]"><aside className="fixed inset-y-0 left-0 z-30 hidden w-[240px] flex-col text-white md:flex" style={{ background: 'var(--color-sidebar-bg)' }}><div className="flex h-14 items-center gap-2 border-b border-white/10 px-5 font-semibold"><Palette size={18} /> CampusOS</div><nav className="flex-1 space-y-1 p-3">{links.map(([to, label, Icon]) => <NavLink key={to} to={to} className={({ isActive }) => `flex h-9 items-center gap-3 rounded-lg px-3 text-sm transition ${isActive ? 'bg-white/15 text-white' : 'text-slate-300 hover:bg-white/10 hover:text-white'}`}><Icon size={17} />{label}</NavLink>)}</nav></aside><header className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-slate-200 bg-white px-4 md:px-5"><div className="text-sm font-medium text-slate-500">{root ? 'Root Console' : 'School Administration'}</div><div className="flex items-center gap-2.5"><div className="flex items-center gap-2.5" title={user?.full_name}><div className="flex h-9 w-9 items-center justify-center rounded-full text-xs font-semibold text-white shadow-sm ring-2 ring-slate-100" style={{ background: 'var(--color-primary)' }}>{initials}</div><div className="hidden leading-tight sm:block"><p className="text-sm font-medium text-slate-800">{user?.full_name}</p><p className="mt-0.5 text-[11px] text-slate-500">{roleLabel}</p></div></div><button onClick={logout} title="Sign out" aria-label="Sign out" className="group flex h-9 w-9 items-center justify-center rounded-full border border-slate-200 bg-white text-slate-500 shadow-sm transition hover:border-red-200 hover:bg-red-50 hover:text-red-600 hover:shadow"><LogOut size={16} className="transition-transform group-hover:translate-x-0.5" /></button></div></header><main className="p-4 md:p-5"><Outlet /></main></div>
}
