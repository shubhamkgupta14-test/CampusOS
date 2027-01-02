import { RouteSkeleton } from '../components/ui/PageSkeletons'
import { Badge } from '../components/ui/Badge'
import { can, pageResource, roleLabel as labelRole } from './permissions'
import { Wallet, BookOpen, ClipboardCheck, CalendarDays, ChevronDown, GraduationCap, LayoutDashboard, LogOut, School, Settings, ShieldCheck, UserRound, Users } from 'lucide-react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useEffect, useRef, useState } from 'react'
import { useAuth } from './AuthContext'
import { useTheme } from './ThemeProvider'

const schoolNav = [
 ['/dashboard','Dashboard',LayoutDashboard],
 ['/sessions','Sessions',CalendarDays], ['/classes','Classes',School], ['/subjects','Subjects',BookOpen], ['/timetable','Timetable',CalendarDays],
 ['/admissions','Admissions',GraduationCap], ['/students','Students',Users], ['/teachers','Teachers',Users], ['/sessions/rollover','Promotion / Rollover',GraduationCap],
 ['/certificates','Documents & Certificates',BookOpen], ['/attendance','Attendance',ClipboardCheck], ['/events','Events & Holidays',CalendarDays],
 ['/fees','Fees',Wallet],
 ['/settings','Settings',Settings], ['/data-explorer','Data Explorer',BookOpen], ['/audit-logs','Audit Logs',ShieldCheck],
] as const
const rootNav = [['/root/dashboard', 'Dashboard', LayoutDashboard], ['/root/schools', 'Schools', School], ['/root/schools/manage', 'Lifecycle', ShieldCheck], ['/root/audit-logs', 'Audit Logs', ShieldCheck]] as const

export function AppShell({ root = false, loading = false }: { root?: boolean; loading?: boolean }) {
  const { user, logout } = useAuth(); const links = root ? rootNav : schoolNav.filter(([path]) => can(user?.role, pageResource(path)))
  const group = (path: string) => path.includes('dashboard') ? 'Overview' : ['/sessions','/classes','/subjects','/timetable'].includes(path) ? 'Academic Setup' : ['/admissions','/students','/teachers','/sessions/rollover'].includes(path) ? 'People & Admissions' : ['/attendance','/events','/certificates'].includes(path) ? 'Daily Operations' : path === '/fees' ? 'Finance' : 'System'
  const { pathname } = useLocation()
  const { school } = useTheme()
  const activeSession = school?.active_session_name
  const logo=school?.theme_config.logo_data||school?.theme_config.logo_url
  const schoolName = root ? 'CampusOS' : school?.name || 'School'
  const pageTitle = pathname.endsWith('/profile') ? 'Profile' : pathname === '/fees/structures' ? 'Fee structures' : [...links].sort((a, b) => b[0].length - a[0].length).find(([to]) => pathname === to || pathname.startsWith(`${to}/`))?.[1] || 'Dashboard'
  useEffect(() => {
    document.title = `${pageTitle} | ${schoolName}`
    return () => { document.title = 'CampusOS' }
  }, [pageTitle, schoolName])
  const navigate = useNavigate(); const [profileOpen, setProfileOpen] = useState(false)
  const profileRef = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (!profileOpen) return
    const closeOnOutsideClick = (event: PointerEvent) => { if (profileRef.current && !profileRef.current.contains(event.target as Node)) setProfileOpen(false) }
    document.addEventListener('pointerdown', closeOnOutsideClick)
    return () => document.removeEventListener('pointerdown', closeOnOutsideClick)
  }, [profileOpen])
  const initials = user?.full_name.split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join('').toUpperCase() || 'U'
  const roleLabel = user?.role === 'ROOT' ? 'Platform owner' : labelRole(user?.role ?? '')
  return <div className="min-h-screen md:pl-[240px]">
    <aside className="fixed inset-y-0 left-0 z-30 hidden w-[240px] flex-col text-white md:flex" style={{ background: 'var(--color-sidebar-bg)' }}>
      <div className="flex flex-col items-center gap-3 border-b border-white/10 px-4 py-5" title={schoolName}><div className="flex h-16 w-16 items-center justify-center overflow-hidden rounded-2xl border border-white/20 bg-white/10">{typeof logo === 'string' && /^(https?:|data:image\/)/.test(logo) ? <img src={logo as string} alt={`${schoolName} logo`} className="h-full w-full object-contain" /> : <School size={32} className="text-white" />}</div><span className="text-center text-sm font-semibold leading-snug">{schoolName}</span>{!root && <div className="space-y-1 text-center text-[11px] text-white/70">{!!school?.theme_config.board_type && <p>{String(school.theme_config.board_type)}</p>}{!!school?.theme_config.affiliation_no && <p>Affiliation: {String(school.theme_config.affiliation_no)}</p>}</div>}</div>
      <nav className="min-h-0 flex-1 space-y-4 overflow-y-auto p-3">{['Overview', 'Academic Setup', 'People & Admissions', 'Daily Operations', 'Finance', 'System'].map(section => links.some(([path]) => group(path) === section) && <section key={section}><p className="mb-1 px-3 text-[10px] font-semibold uppercase tracking-wider text-slate-400">{section}</p><div className="space-y-1">{links.filter(([path]) => group(path) === section).map(([to, label, Icon]) => <NavLink end={!['/fees', '/students', '/teachers'].includes(to)} key={to} to={to} className={({ isActive }) => `flex h-9 items-center gap-3 rounded-lg px-3 text-sm transition ${isActive ? 'bg-white/15 text-white' : 'text-slate-300 hover:bg-white/10 hover:text-white'}`}><Icon size={17} />{label}</NavLink>)}</div></section>)}</nav>
    </aside>
    <header className="sticky top-0 z-20 flex h-14 items-center justify-between gap-3 border-b border-slate-200 bg-white px-4 md:px-5">
      <div className="min-w-0 truncate text-sm font-semibold text-slate-800">{pageTitle}</div>
      {!root && activeSession && <div className="ml-auto"><Badge tone="brand">Session {activeSession}</Badge></div>}<div ref={profileRef} className="relative shrink-0"><button onClick={() => setProfileOpen(!profileOpen)} disabled={loading} aria-label="Open profile menu" aria-expanded={profileOpen} aria-haspopup="menu" className="flex items-center gap-2 rounded-lg px-1 py-1"><span className="hidden text-right leading-tight sm:block"><span className="block text-xs font-medium text-slate-800">{user?.full_name}</span><span className="mt-0.5 block text-[10px] text-slate-500">{roleLabel}</span></span><span className="relative flex h-9 w-9 items-center justify-center rounded-full border border-transparent text-xs font-semibold text-white shadow-sm ring-2 ring-slate-100 transition hover:border-slate-200 hover:brightness-95 hover:shadow-md" style={{ background: 'var(--color-primary)' }}>{initials}</span><ChevronDown size={16} className={`text-slate-400 transition-transform ${profileOpen ? 'rotate-180' : ''}`} /></button>{profileOpen && <div role="menu" className="absolute right-0 top-12 z-50 w-48 overflow-hidden rounded-xl border border-slate-200 bg-white p-1.5 shadow-lg"><button role="menuitem" onClick={() => { setProfileOpen(false); navigate(root ? '/root/profile' : '/profile') }} className="flex h-9 w-full items-center gap-2.5 rounded-lg px-3 text-left text-sm text-slate-700 transition hover:bg-slate-50"><UserRound size={16} className="text-slate-500" />Profile</button><button role="menuitem" onClick={() => { setProfileOpen(false); logout() }} className="flex h-9 w-full items-center gap-2.5 rounded-lg px-3 text-left text-sm text-slate-700 transition hover:bg-red-50 hover:text-red-600"><LogOut size={16} />Logout</button></div>}</div>
    </header>
    <main className="p-4 md:p-5"><>{loading ? <RouteSkeleton path={pathname} root={root}/> : <Outlet />}</></main>
  </div>
}



