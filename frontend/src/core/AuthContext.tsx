import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { Navigate } from 'react-router-dom'
import { api } from './apiClient'

export type User = { id: string; school_id: string | null; email: string; full_name: string; role: 'ROOT' | 'GLOBAL_ADMIN' }
type AuthValue = { user: User | null; loading: boolean; login: () => Promise<User>; logout: () => void }
const AuthContext = createContext<AuthValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  async function load() { try { setUser(await api<User>('/auth/me', { suppressToast: true })) } catch { setUser(null) } finally { setLoading(false) } }
  useEffect(() => { void load() }, [])
  async function login() { const value = await api<User>('/auth/me', { suppressToast: true }); setUser(value); return value }
  function logout() { void api('/auth/logout', { method: 'POST' }).finally(() => setUser(null)) }
  return <AuthContext.Provider value={{ user, loading, login, logout }}>{children}</AuthContext.Provider>
}

export function useAuth() { const value = useContext(AuthContext); if (!value) throw new Error('AuthProvider missing'); return value }
export function ProtectedRoute({ role, children }: { role: User['role']; children: ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="p-5 text-sm text-slate-500">Loading…</div>
  if (!user || user.role !== role) return <Navigate to={role === 'ROOT' ? '/root/login' : '/login'} replace />
  return children
}
