import { FieldLabel } from '../../components/ui/FieldLabel'
import { FormSettingsSkeleton } from '../../components/ui/PageSkeletons'
import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../../core/apiClient'
import { useAuth } from '../../core/AuthContext'
import { showToast } from '../../core/Toast'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'

type Setup = { qr_code_data_uri: string; secret: string }

export function MfaSetupPage() {
  const [checking,setChecking]=useState(true)
  const { user, login } = useAuth(); const navigate = useNavigate(); const [otp, setOtp] = useState(''); const [setup, setSetup] = useState<Setup | null>(null); const [recoveryCodes, setRecoveryCodes] = useState<string[]>([]); const [copied, setCopied] = useState(false); const [busy, setBusy] = useState(false)
  useEffect(() => { void api<{ enabled: boolean }>('/profile/mfa').then((status) => { if (status.enabled) void login().then(value=>navigate(value.must_set_password?'/setup/password':value.role === 'ROOT' ? '/root/dashboard' : '/dashboard', { replace: true })) }).catch(() => undefined).finally(()=>setChecking(false)) }, [navigate, user?.role,login])
  async function begin() { setBusy(true); try { setSetup(await api<Setup>('/profile/mfa/setup', { method: 'POST', body: JSON.stringify({}) })) } catch { /* API toast is shown globally */ } finally { setBusy(false) } }
  async function enable(event: FormEvent) { event.preventDefault(); setBusy(true); try { const result = await api<{ recovery_codes: string[] }>('/profile/mfa/enable', { method: 'POST', body: JSON.stringify({ otp }) }); setRecoveryCodes(result.recovery_codes); showToast('MFA enabled. Save your recovery codes.', 'success') } catch { /* API toast is shown globally */ } finally { setBusy(false) } }
  async function copyCodes() { await navigator.clipboard.writeText(recoveryCodes.join('\n')); setCopied(true) }
  async function finish() { const value=await login();navigate(value.must_set_password?'/setup/password':value.role === 'ROOT' ? '/root/dashboard' : '/dashboard', { replace: true }) }
  if(checking) return <main className="flex min-h-screen items-center justify-center bg-slate-100 p-4"><div className="w-full max-w-[620px]"><FormSettingsSkeleton variant="auth"/></div></main>
  return <main className="flex min-h-screen items-center justify-center bg-slate-100 p-4"><section className="w-full max-w-[620px] rounded-xl border border-slate-200 bg-white p-6 shadow-sm"><p className="text-xs font-semibold uppercase tracking-wider text-[var(--color-primary)]">Account setup</p><h1 className="mt-2 text-xl font-semibold">Secure your account with MFA</h1><p className="mt-1 text-sm text-slate-500">Multi-factor authentication is required before continuing to CampusOS.</p>{recoveryCodes.length > 0 ? <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50 p-4"><h2 className="text-sm font-semibold text-amber-900">Save your recovery codes</h2><p className="mt-1 text-xs text-amber-800">These codes are shown once. Store them somewhere safe.</p><div className="mt-3 grid grid-cols-2 gap-2 rounded-lg bg-white p-3 font-mono text-sm text-slate-700">{recoveryCodes.map((code) => <span key={code}>{code}</span>)}</div><div className="mt-4 flex justify-end gap-2"><Button variant="secondary" onClick={() => void copyCodes()}>{copied ? 'Copied' : 'Copy codes'}</Button><Button onClick={finish}>Yes, I copied</Button></div></div> : !setup ? <div className="mt-6"><p className="text-sm text-slate-600">Set up your authenticator app to continue.</p><Button className="mt-4" onClick={() => void begin()} disabled={busy}>{busy ? 'Starting setup...' : 'Continue'}</Button></div> : <div className="mt-6"><div className="flex flex-col gap-5 sm:flex-row sm:items-start"><img src={setup.qr_code_data_uri} alt="Scan this QR code with your authenticator app" className="h-48 w-48 rounded-lg border bg-white p-2" /><div className="min-w-0"><p className="text-xs font-medium text-slate-600">Secret key</p><p className="mt-1 break-all rounded-lg bg-slate-50 p-3 font-mono text-xs text-slate-700">{setup.secret}</p><p className="mt-2 text-xs text-slate-500">Scan the QR code, then enter the 6-digit code below.</p></div></div><form onSubmit={enable} className="mt-6 flex max-w-sm items-end gap-2"><FieldLabel className="flex-1 text-xs font-medium text-slate-600">Authenticator code<Input className="mt-1" inputMode="numeric" maxLength={6} value={otp} onChange={(event) => setOtp(event.target.value.replace(/\D/g, '').slice(0, 6))} placeholder="000000" required /></FieldLabel><Button disabled={busy || otp.length !== 6}>{busy ? 'Verifying...' : 'Enable MFA'}</Button></form></div>}</section></main>
}










