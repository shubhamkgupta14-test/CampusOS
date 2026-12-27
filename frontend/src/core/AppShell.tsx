import { Wallet, BookOpen, ClipboardCheck, CalendarDays, ChevronDown, GraduationCap, LayoutDashboard, LogOut, Palette, School, Settings, ShieldCheck, UserRound, Users } from 'lucide-react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useEffect, useRef, useState } from 'react'
import { useAuth } from './AuthContext'

const schoolNav = [
  ['/dashboard', 'Dashboard', LayoutDashboard], ['/sessions', 'Sessions', CalendarDays], ['/classes', 'Classes', School],
  ['/sessions/rollover', 'Promotion / Rollover', GraduationCap], ['/subjects', 'Subjects', BookOpen], ['/teachers', 'Teachers', Users],
  ['/admissions', 'Admissions', GraduationCap], ['/attendance', 'Attendance', ClipboardCheck], ['/fees', 'Fees', Wallet], ['/students', 'Students', Users], ['/settings', 'Settings', Settings],
] as const
const rootNav = [['/root/dashboard', 'Dashboard', LayoutDashboard], ['/root/schools', 'Schools', School], ['/root/schools/manage', 'Lifecycle', ShieldCheck]] as const

export function AppShell({ root = false }: { root?: boolean }) {
  const { user, logout } = useAuth(); const links = root ? rootNav : schoolNav
  const navigate = useNavigate(); const [profileOpen, setProfileOpen] = useState(false)
  const profileRef = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!profileOpen) return
    const closeOnOutsideClick = (event: PointerEvent) => { if (profileRef.current && !profileRef.current.contains(event.target as Node)) setProfileOpen(false) }
    document.addEventListener('pointerdown', closeOnOutsideClick)
    return () => document.removeEventListener('pointerdown', closeOnOutsideClick)
  }, [profileOpen])
  const initials = user?.full_name.split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join('').toUpperCase() || 'U'
  const roleLabel = user?.role === 'ROOT' ? 'Platform owner' : 'Global admin'
  return <div className="min-h-screen md:pl-[240px]"><aside className="fixed inset-y-0 left-0 z-30 hidden w-[240px] flex-col text-white md:flex" style={{ background: 'var(--color-sidebar-bg)' }}><div className="flex h-14 items-center gap-2 border-b border-white/10 px-5 font-semibold"><Palette size={18} /> CampusOS</div><nav className="flex-1 space-y-1 p-3">{links.map(([to, label, Icon]) => <NavLink end={to !== '/fees'} key={to} to={to} className={({ isActive }) => `flex h-9 items-center gap-3 rounded-lg px-3 text-sm transition ${isActive ? 'bg-white/15 text-white' : 'text-slate-300 hover:bg-white/10 hover:text-white'}`}><Icon size={17} />{label}</NavLink>)}</nav></aside><header className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-slate-200 bg-white px-4 md:px-5"><div className="text-sm font-medium text-slate-500">{root ? 'Root Console' : 'School Administration'}</div><div ref={profileRef} className="relative"><button onClick={() => setProfileOpen(!profileOpen)} aria-label="Open profile menu" aria-expanded={profileOpen} aria-haspopup="menu" className="flex items-center gap-2 rounded-lg px-1 py-1"><span className="hidden text-right leading-tight sm:block"><span className="block text-sm font-medium text-slate-800">{user?.full_name}</span><span className="mt-0.5 block text-[11px] text-slate-500">{roleLabel}</span></span><span className="relative flex h-9 w-9 items-center justify-center rounded-full border border-transparent text-xs font-semibold text-white shadow-sm ring-2 ring-slate-100 transition hover:border-slate-200 hover:brightness-95 hover:shadow-md" style={{ background: 'var(--color-primary)' }}>{initials}</span><ChevronDown size={16} className={`text-slate-400 transition-transform ${profileOpen ? 'rotate-180' : ''}`} /></button>{profileOpen && <div role="menu" className="absolute right-0 top-12 z-50 w-48 overflow-hidden rounded-xl border border-slate-200 bg-white p-1.5 shadow-lg"><button role="menuitem" onClick={() => { setProfileOpen(false); navigate(root ? '/root/profile' : '/profile') }} className="flex h-9 w-full items-center gap-2.5 rounded-lg px-3 text-left text-sm text-slate-700 transition hover:bg-slate-50"><UserRound size={16} className="text-slate-500" />Profile</button><button role="menuitem" onClick={() => { setProfileOpen(false); logout() }} className="flex h-9 w-full items-center gap-2.5 rounded-lg px-3 text-left text-sm text-slate-700 transition hover:bg-red-50 hover:text-red-600"><LogOut size={16} />Logout</button></div>}</div></header><main className="p-4 md:p-5"><Outlet /></main></div>
}



