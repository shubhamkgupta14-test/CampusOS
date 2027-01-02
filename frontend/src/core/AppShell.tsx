import { lockPageScroll } from "../components/ui/scrollLock";
import { RouteSkeleton } from "../components/ui/PageSkeletons";
import { Badge } from "../components/ui/Badge";
import { can, pageResource, roleLabel as labelRole } from "./permissions";
import {
  Database,
  Menu,
  X,
  Wallet,
  BookOpen,
  ClipboardCheck,
  CalendarDays,
  ChevronDown,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  School,
  Settings,
  ShieldCheck,
  UserRound,
  Users,
} from "lucide-react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useEffect, useRef, useState } from "react";
import { useAuth } from "./AuthContext";
import { useTheme } from "./ThemeProvider";

const schoolNav = [
  ["/dashboard", "Dashboard", LayoutDashboard],
  ["/sessions", "Sessions", CalendarDays],
  ["/classes", "Classes", School],
  ["/subjects", "Subjects", BookOpen],
  ["/timetable", "Timetable", CalendarDays],
  ["/admissions", "Admissions", GraduationCap],
  ["/students", "Students", Users],
  ["/teachers", "Teachers", Users],
  ["/sessions/rollover", "Promotion / Rollover", GraduationCap],
  ["/certificates", "Documents & Certificates", BookOpen],
  ["/attendance", "Attendance", ClipboardCheck],
  ["/events", "Events & Holidays", CalendarDays],
  ["/fees", "Fees", Wallet],
  ["/settings", "Settings", Settings],
  ["/data-migration", "Data Migration", Database],
  ["/data-explorer", "Data Explorer", BookOpen],
  ["/audit-logs", "Audit Logs", ShieldCheck],
] as const;
const rootNav = [
  ["/root/dashboard", "Dashboard", LayoutDashboard],
  ["/root/schools", "Schools", School],
  ["/root/schools/manage", "Lifecycle", ShieldCheck],
  ["/root/audit-logs", "Audit Logs", ShieldCheck],
] as const;

export function AppShell({
  root = false,
  loading = false,
}: {
  root?: boolean;
  loading?: boolean;
}) {
  const { user, logout } = useAuth();
  const links = root
    ? rootNav
    : schoolNav.filter(([path]) => can(user?.role, pageResource(path)));
  const group = (path: string) =>
    path.includes("dashboard")
      ? "Overview"
      : ["/sessions", "/classes", "/subjects", "/timetable"].includes(path)
        ? "Academic Setup"
        : [
              "/admissions",
              "/students",
              "/teachers",
              "/sessions/rollover",
            ].includes(path)
          ? "People & Admissions"
          : ["/attendance", "/events", "/certificates"].includes(path)
            ? "Daily Operations"
            : path === "/fees"
              ? "Finance"
              : "System";
  const { pathname } = useLocation();
  const { school } = useTheme();
  const activeSession = school?.active_session_name;
  const logo = school?.theme_config.logo_data || school?.theme_config.logo_url;
  const schoolName = root ? "CampusOS" : school?.name || "School";
  const pageTitle = pathname.endsWith("/profile")
    ? "Profile"
    : pathname === "/fees/structures"
      ? "Fee structures"
      : [...links]
          .sort((a, b) => b[0].length - a[0].length)
          .find(
            ([to]) => pathname === to || pathname.startsWith(`${to}/`),
          )?.[1] || "Dashboard";
  useEffect(() => {
    document.title = `${pageTitle} | ${schoolName}`;
    return () => {
      document.title = "CampusOS";
    };
  }, [pageTitle, schoolName]);
  const [navigationOpen,setNavigationOpen]=useState(false);
  const navigationRef=useRef<HTMLElement>(null);
  useEffect(()=>{if(!navigationOpen)return;const previous=document.activeElement as HTMLElement|null;const unlock=lockPageScroll();const closeOnWide=()=>{if(window.matchMedia("(min-width: 1024px)").matches)setNavigationOpen(false)};const keyboard=(event:KeyboardEvent)=>{if(event.key==="Escape"){event.preventDefault();setNavigationOpen(false)}if(event.key==="Tab"){const items=[...navigationRef.current?.querySelectorAll<HTMLElement>("a,button")??[]];const first=items[0],last=items.at(-1);if(!navigationRef.current?.contains(document.activeElement)||(!event.shiftKey&&document.activeElement===last)||(event.shiftKey&&document.activeElement===first)){event.preventDefault();(event.shiftKey?last:first)?.focus()}}};navigationRef.current?.querySelector<HTMLElement>("button")?.focus();window.addEventListener("resize",closeOnWide);document.addEventListener("keydown",keyboard);return()=>{unlock();window.removeEventListener("resize",closeOnWide);document.removeEventListener("keydown",keyboard);previous?.focus({preventScroll:true})}},[navigationOpen]);
  const navigate = useNavigate();
  const [profileOpen, setProfileOpen] = useState(false);
  const profileRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!profileOpen) return;
    const closeOnOutsideClick = (event: PointerEvent) => {
      if (
        profileRef.current &&
        !profileRef.current.contains(event.target as Node)
      )
        setProfileOpen(false);
    };
    document.addEventListener("pointerdown", closeOnOutsideClick);
    return () =>
      document.removeEventListener("pointerdown", closeOnOutsideClick);
  }, [profileOpen]);
  const initials =
    user?.full_name
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0])
      .join("")
      .toUpperCase() || "U";
  const roleLabel =
    user?.role === "ROOT" ? "Platform owner" : labelRole(user?.role ?? "");
  return (
    <div className="min-h-screen min-w-0 lg:pl-[240px]">
      {navigationOpen&&<button type="button" aria-label="Close navigation backdrop" className="fixed inset-0 z-30 bg-slate-950/40 lg:hidden" onClick={()=>setNavigationOpen(false)}/>}
      <aside ref={navigationRef} id="app-navigation" role={navigationOpen?'dialog':undefined} aria-modal={navigationOpen||undefined} aria-label={navigationOpen?'School navigation':undefined}
        className={`fixed inset-y-0 left-0 z-40 flex w-[min(280px,86vw)] flex-col text-white transition-transform lg:visible lg:w-[240px] lg:translate-x-0 ${navigationOpen?'visible translate-x-0':'invisible -translate-x-full'}`}
        style={{ background: "var(--color-sidebar-bg)" }}
      >
        <button type="button" aria-label="Close navigation" className="absolute right-3 top-3 rounded-lg p-2 hover:bg-white/10 lg:hidden" onClick={()=>setNavigationOpen(false)}><X size={18}/></button>
        <div
          className="flex flex-col items-center gap-3 border-b border-white/10 px-4 py-5"
          title={schoolName}
        >
          <div className="flex h-16 w-16 items-center justify-center overflow-hidden rounded-2xl border border-white/20 bg-white/10">
            {typeof logo === "string" &&
            /^(https?:|data:image\/)/.test(logo) ? (
              <img
                src={logo as string}
                alt={`${schoolName} logo`}
                className="h-full w-full object-contain"
              />
            ) : (
              <School size={32} className="text-white" />
            )}
          </div>
          <span className="text-center text-sm font-semibold leading-snug">
            {schoolName}
          </span>
          {!root && (
            <div className="space-y-1 text-center text-[11px] text-white/70">
              {!!school?.theme_config.board_type && (
                <p>Board: {String(school.theme_config.board_type)}</p>
              )}
              {!!school?.theme_config.affiliation_no && (
                <p>Affiliation: {String(school.theme_config.affiliation_no)}</p>
              )}
            </div>
          )}
        </div>
        <nav className="min-h-0 flex-1 space-y-4 overflow-y-auto p-3">
          {[
            "Overview",
            "Academic Setup",
            "People & Admissions",
            "Daily Operations",
            "Finance",
            "System",
          ].map(
            (section) =>
              links.some(([path]) => group(path) === section) && (
                <section key={section}>
                  <p className="mb-1 px-3 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                    {section}
                  </p>
                  <div className="space-y-1">
                    {links
                      .filter(([path]) => group(path) === section)
                      .map(([to, label, Icon]) => (
                        <NavLink
                          end={
                            !["/fees", "/students", "/teachers"].includes(to)
                          }
                          key={to}
                          to={to}
                          onClick={()=>setNavigationOpen(false)}
                          className={({ isActive }) =>
                            `flex h-9 items-center gap-3 rounded-lg px-3 text-sm transition ${isActive ? "bg-white/15 text-white" : "text-slate-300 hover:bg-white/10 hover:text-white"}`
                          }
                        >
                          <Icon size={17} />
                          {label}
                        </NavLink>
                      ))}
                  </div>
                </section>
              ),
          )}
        </nav>
      </aside>
      <header aria-hidden={navigationOpen||undefined} className="sticky top-0 z-20 flex h-14 min-w-0 items-center justify-between gap-2 border-b border-slate-200 bg-white px-3 sm:gap-3 sm:px-5">
        <button type="button" aria-label="Open navigation" aria-expanded={navigationOpen} aria-controls="app-navigation" className="shrink-0 rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden" onClick={()=>setNavigationOpen(true)}><Menu size={20}/></button>
        <div className="flex min-w-0 flex-1 flex-wrap items-center gap-x-3 gap-y-0.5"><span className="min-w-0 truncate text-sm font-semibold text-slate-800">{pageTitle}</span><span className="max-w-full truncate text-[10px] text-slate-500 sm:border-l sm:pl-3 sm:text-xs">{roleLabel}</span></div>
        {!root && activeSession && (
          <div className="ml-auto hidden shrink-0 sm:block">
            <Badge tone="brand">Session {activeSession}</Badge>
          </div>
        )}
        <div ref={profileRef} className="relative shrink-0">
          <button
            onClick={() => setProfileOpen(!profileOpen)}
            disabled={loading}
            aria-label="Open profile menu"
            aria-expanded={profileOpen}
            aria-haspopup="menu"
            className="flex items-center gap-2 rounded-lg px-1 py-1"
          >
            <span className="hidden text-right leading-tight sm:block">
              <span className="block text-xs font-medium text-slate-800">
                {user?.full_name}
              </span>

            </span>
            <span
              className="relative flex h-9 w-9 items-center justify-center rounded-full border border-transparent text-xs font-semibold text-white shadow-sm ring-2 ring-slate-100 transition hover:border-slate-200 hover:brightness-95 hover:shadow-md"
              style={{ background: "var(--color-primary)" }}
            >
              {initials}
            </span>
            <ChevronDown
              size={16}
              className={`text-slate-400 transition-transform ${profileOpen ? "rotate-180" : ""}`}
            />
          </button>
          {profileOpen && (
            <div
              role="menu"
              className="absolute right-0 top-12 z-50 w-48 overflow-hidden rounded-xl border border-slate-200 bg-white p-1.5 shadow-lg"
            >
              <button
                role="menuitem"
                onClick={() => {
                  setProfileOpen(false);
                  navigate(root ? "/root/profile" : "/profile");
                }}
                className="flex h-9 w-full items-center gap-2.5 rounded-lg px-3 text-left text-sm text-slate-700 transition hover:bg-slate-50"
              >
                <UserRound size={16} className="text-slate-500" />
                Profile
              </button>
              <button
                role="menuitem"
                onClick={() => {
                  setProfileOpen(false);
                  logout();
                }}
                className="flex h-9 w-full items-center gap-2.5 rounded-lg px-3 text-left text-sm text-slate-700 transition hover:bg-red-50 hover:text-red-600"
              >
                <LogOut size={16} />
                Logout
              </button>
            </div>
          )}
        </div>
      </header>
      <main data-app-main aria-hidden={navigationOpen||undefined} className="min-w-0 p-3 sm:p-4 lg:p-5">
        <>
          {loading ? <RouteSkeleton path={pathname} root={root} /> : <Outlet />}
        </>
      </main>
    </div>
  );
}
