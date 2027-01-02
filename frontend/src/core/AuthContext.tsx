import { AppShell } from './AppShell'
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { can, pageResource, staffRoles, type Role } from './permissions'
import { Navigate, useLocation } from 'react-router-dom'
import { api } from './apiClient'
import { closeSessionRequests, openSessionRequests, trackLogout } from './sessionRequests'

export type User = { id: string; school_id: string | null; email: string; full_name: string; role: Role; must_set_password?:boolean; mfa_setup_required?:boolean }
type AuthValue = { user: User | null; loading: boolean; login: () => Promise<User>; logout: () => void }
const AuthContext = createContext<AuthValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const version = useRef(0)
  const loggingOut = useRef<Promise<void> | null>(null)
  useEffect(() => {
    const current = ++version.current
    const controller = new AbortController()
    openSessionRequests()
    void api<User>('/auth/me', { suppressToast: true, signal: controller.signal }).then((value) => {
      if (current === version.current) setUser(value)
    }).catch(() => { if (current === version.current) setUser(null) }).finally(() => {
      if (current === version.current) setLoading(false)
    })
    return () => { version.current += 1; controller.abort() }
  }, [])
  const login = useCallback(async () => {
    await loggingOut.current
    const current = ++version.current
    openSessionRequests()
    try {
      const value = await api<User>('/auth/me', { suppressToast: true })
      if (current !== version.current) throw new DOMException('Session changed', 'AbortError')
      setUser(value); setLoading(false); return value
    } catch (error) {
      if (current === version.current) { setUser(null); setLoading(false) }
      throw error
    }
  }, [])
  function logout() {
    if (loggingOut.current) return
    version.current += 1
    closeSessionRequests()
    setUser(null); setLoading(false)
    loggingOut.current = api<void>('/auth/logout', { method: 'POST' }).catch(() => undefined).finally(() => { loggingOut.current = null })
    trackLogout(loggingOut.current)
  }
  return <AuthContext.Provider value={{ user, loading, login, logout }}>{children}</AuthContext.Provider>
}

export function useAuth() { const value = useContext(AuthContext); if (!value) throw new Error('AuthProvider missing'); return value }
export function ProtectedRoute({ role, children }: { role: User['role']; children: ReactNode }) {
  const { user, loading } = useAuth()
  const { pathname } = useLocation()
  if (loading) return <AppShell root={role === 'ROOT'} loading />
  if (!user || (role === 'ROOT' ? user.role !== 'ROOT' : user.role !== 'GLOBAL_ADMIN' && !staffRoles.includes(user.role as typeof staffRoles[number]))) return <Navigate to={role === 'ROOT' ? '/root/login' : '/login'} replace />
  if(user.must_set_password)return <Navigate to="/setup/password" replace/>
  if(user.mfa_setup_required)return <Navigate to="/setup/mfa" replace/>
  if (role !== 'ROOT' && pageResource(pathname) !== 'self' && !can(user.role, pageResource(pathname))) return <section className="rounded-xl border bg-white p-6"><h1 className="text-base font-semibold">Access denied</h1><p className="mt-2 text-sm text-slate-500">Your role does not have access to this page.</p></section>
  return children
}
