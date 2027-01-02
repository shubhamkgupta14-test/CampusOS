import { FieldLabel } from '../../components/ui/FieldLabel'
import { useSchoolLoginAppearance } from './useSchoolLoginAppearance'
import { developmentPassword, developmentRootLink, type PublicConfig } from './publicConfig'
import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../../core/apiClient'
import { useAuth } from '../../core/AuthContext'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { PasswordInput } from '../../components/ui/PasswordInput'
import loginBackground from '../../../image.png'

type Token = { access_token: string; must_set_password: boolean; mfa_required?: boolean; mfa_challenge_token?: string | null; mfa_setup_required?: boolean }
function AuthCard({ root }: { root: boolean }) {
  const [email, setEmail] = useState('')
  const [schoolCode, setSchoolCode] = useState('')
  const [password, setPassword] = useState('')
  const [challengeToken, setChallengeToken] = useState('')
  const [mfaCode, setMfaCode] = useState('')
  const [useRecovery, setUseRecovery] = useState(false)
  const [showRootLink, setShowRootLink] = useState(false)
  const [, setError] = useState(''); const [busy, setBusy] = useState(false)
  const { login } = useAuth(); const navigate = useNavigate()
  const loginAppearance = useSchoolLoginAppearance(root,schoolCode)
  useEffect(() => {
    let cancelled = false
    void api<PublicConfig>('/config/public', { suppressToast: true }).then((config) => {
      if (cancelled) return
      setShowRootLink(developmentRootLink(config))
      const preset = developmentPassword(config)
      if (preset) {
        if (root) setEmail((current) => current || 'root@campusos.dev')
        setPassword((current) => current || preset)
      }
    }).catch(() => undefined)
    return () => { cancelled = true }
  }, [root])

  async function submit(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError('')
    try {
      const token = await api<Token>(root ? '/auth/root/login' : '/auth/login', { method: 'POST', body: JSON.stringify(root ? { email, password } : { school_code: schoolCode, email, password }) })
      if (token.mfa_required && token.mfa_challenge_token) { setChallengeToken(token.mfa_challenge_token); return }
      const user = await login(); navigate(token.mfa_setup_required ? '/setup/mfa' : user.role === 'ROOT' ? '/root/dashboard' : '/dashboard')
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Unable to sign in') } finally { setBusy(false) }
  }

  async function verifyMfa(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError('')
    try {
      await api<Token>('/auth/mfa/verify', { method: 'POST', body: JSON.stringify(useRecovery ? { challenge_token: challengeToken, recovery_code: mfaCode } : { challenge_token: challengeToken, otp: mfaCode }) })
      const user = await login(); navigate(user.role === 'ROOT' ? '/root/dashboard' : '/dashboard')
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Unable to verify MFA') } finally { setBusy(false) }
  }

  return <main className="flex min-h-screen items-center justify-center bg-cover bg-center bg-no-repeat p-4" style={loginAppearance ?? { backgroundImage: `linear-gradient(rgb(15 23 42 / 35%), rgb(15 23 42 / 35%)), url(${loginBackground})` }}><form autoComplete="off" onSubmit={challengeToken ? verifyMfa : submit} className="w-full max-w-[380px] rounded-xl border border-slate-200 bg-white p-6 shadow-xl">{challengeToken ? <><div className="mb-5"><h1 className="text-xl font-semibold tracking-tight">Verify your sign-in</h1><p className="mt-1 text-sm text-slate-500">Enter the code from your authenticator app to continue.</p></div><div className="space-y-4"><FieldLabel className="block text-xs font-medium text-slate-600">{useRecovery ? 'Recovery code' : '6-digit authenticator code'}<Input inputSize="lg" inputMode={useRecovery ? 'text' : 'numeric'} maxLength={useRecovery ? 20 : 6} value={mfaCode} onChange={(event) => setMfaCode(useRecovery ? event.target.value.toUpperCase() : event.target.value.replace(/\D/g, '').slice(0, 6))} className="mt-1" placeholder={useRecovery ? 'XXXX-XXXX-XXXX' : '000000'} required /></FieldLabel><Button size="lg" fullWidth disabled={busy || !mfaCode}>{busy ? 'Verifying' : 'Verify and continue'}</Button><button type="button" onClick={() => { setUseRecovery(!useRecovery); setMfaCode('') }} className="w-full text-center text-xs text-slate-500 hover:text-slate-900">{useRecovery ? 'Use authenticator code' : 'Use a recovery code'}</button><button type="button" onClick={() => { setChallengeToken(''); setMfaCode(''); setError('') }} className="w-full text-center text-xs text-slate-400 hover:text-slate-700">Back to sign in</button></div></> : <><div className="mb-5"><h1 className="text-xl font-semibold tracking-tight">{root ? 'Root Console' : 'School sign in'}</h1><p className="mt-1 text-sm text-slate-500">{root ? 'Platform administration access' : 'Use your school code and administrator account'}</p></div><div className="space-y-4">{!root && <FieldLabel className="block text-xs font-medium text-slate-600">School ID<Input inputSize="lg" value={schoolCode} onChange={(e) => setSchoolCode(e.target.value.toUpperCase())} className="mt-1" required /></FieldLabel>}<FieldLabel className="block text-xs font-medium text-slate-600">Email<Input autoComplete={root ? 'off' : 'email'} inputSize="lg" type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="mt-1" required /></FieldLabel><FieldLabel className="block text-xs font-medium text-slate-600">Password<PasswordInput autoComplete={root ? 'new-password' : 'current-password'} inputSize="lg" value={password} onChange={(e) => setPassword(e.target.value)} className="mt-1" required /></FieldLabel><Button size="lg" fullWidth disabled={busy}>{busy ? 'Signing in' : 'Sign in'}</Button></div>{root ? <Link to="/login" className="mt-4 block text-center text-xs text-slate-500 hover:text-slate-900">School login</Link> : showRootLink && <Link to="/root/login" className="mt-4 block text-center text-xs text-slate-500 hover:text-slate-900">Root Console</Link>}</>}</form></main>
}
export const SchoolLoginPage = () => <AuthCard root={false} />
export const RootLoginPage = () => <AuthCard root />









