import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../../core/apiClient'
import { useAuth } from '../../core/AuthContext'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { PasswordInput } from '../../components/ui/PasswordInput'

type Token = { access_token: string; must_set_password: boolean }
const isDevelopment = import.meta.env.VITE_APP_ENV === 'development'
const prefill = isDevelopment && import.meta.env.VITE_DEV_AUTO_PREFILL_PASSWORD === 'true' ? (import.meta.env.VITE_DEV_FIXED_PASSWORD ?? '') : ''

function AuthCard({ root }: { root: boolean }) {
  const [email, setEmail] = useState(root ? 'root@campusos.dev' : '')
  const [schoolCode, setSchoolCode] = useState('')
  const [password, setPassword] = useState(prefill)
  const [error, setError] = useState(''); const [busy, setBusy] = useState(false)
  const { login } = useAuth(); const navigate = useNavigate()
  async function submit(event: FormEvent) { event.preventDefault(); setBusy(true); setError(''); try { const token = await api<Token>(root ? '/auth/root/login' : '/auth/login', { method: 'POST', body: JSON.stringify(root ? { email, password } : { school_code: schoolCode, email, password }) }); const user = await login(token.access_token); navigate(user.role === 'ROOT' ? '/root/dashboard' : '/dashboard') } catch (reason) { setError(reason instanceof Error ? reason.message : 'Unable to sign in') } finally { setBusy(false) } }
  return <main className="flex min-h-screen items-center justify-center bg-slate-100 p-4"><form onSubmit={submit} className="w-full max-w-[380px] rounded-xl border border-slate-200 bg-white p-6 shadow-sm"><div className="mb-5"><h1 className="text-xl font-semibold tracking-tight">{root ? 'Root Console' : 'School sign in'}</h1><p className="mt-1 text-sm text-slate-500">{root ? 'Platform administration access' : 'Use your school code and administrator account'}</p></div><div className="space-y-4">{!root && <label className="block text-xs font-medium text-slate-600">School ID<Input inputSize="lg" value={schoolCode} onChange={(e) => setSchoolCode(e.target.value.toUpperCase())} className="mt-1" required /></label>}<label className="block text-xs font-medium text-slate-600">Email<Input inputSize="lg" type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="mt-1" required /></label><label className="block text-xs font-medium text-slate-600">Password<PasswordInput inputSize="lg" value={password} onChange={(e) => setPassword(e.target.value)} className="mt-1" required /></label>{error && <p className="rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{error}</p>}<Button size="lg" fullWidth disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</Button></div>{!root && isDevelopment && import.meta.env.VITE_SHOW_ROOT_LOGIN_LINK === 'true' && <Link to="/root/login" className="mt-4 block text-center text-xs text-slate-500 hover:text-slate-900">Root Console →</Link>}</form></main>
}
export const SchoolLoginPage = () => <AuthCard root={false} />
export const RootLoginPage = () => <AuthCard root />
