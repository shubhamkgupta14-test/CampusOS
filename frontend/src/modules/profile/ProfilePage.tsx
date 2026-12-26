import { useEffect, useState, type FormEvent } from 'react'
import { api } from '../../core/apiClient'
import { useAuth } from '../../core/AuthContext'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { PageHeader } from '../../components/ui/PageHeader'
import { PasswordInput } from '../../components/ui/PasswordInput'

type Section = 'general' | 'notifications' | 'security' | 'mfa'
type Profile = { id: string; email: string; full_name: string; role: string; profile_image_url: string | null; mfa_enabled: boolean; mfa_skipped: boolean }
type MfaStatus = { enabled: boolean; skipped: boolean; qr_code_data_uri: string | null; otpauth_uri: string | null }
type MfaEnableResponse = MfaStatus & { recovery_codes: string[] }

const tabs: { key: Section; label: string; group: string; disabled?: boolean }[] = [
  { key: 'general', label: 'General', group: 'Profile' },
  { key: 'notifications', label: 'Notifications', group: 'Profile', disabled: true },
  { key: 'security', label: 'Password', group: 'Security' },
  { key: 'mfa', label: 'MFA', group: 'Security' },
]

export function ProfilePage() {
  const { user } = useAuth()
  const [section, setSection] = useState<Section>('general')
  const [profile, setProfile] = useState<Profile | null>(null)
  const [mfa, setMfa] = useState<MfaStatus | null>(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [recoveryCodes, setRecoveryCodes] = useState<string[]>([])
  const [details, setDetails] = useState({ full_name: user?.full_name ?? '', email: user?.email ?? '' })
  const [password, setPassword] = useState({ current_password: '', new_password: '', confirm_password: '' })
  const [otp, setOtp] = useState('')

  useEffect(() => {
    void api<Profile>('/profile').then((data) => { setProfile(data); setDetails({ full_name: data.full_name, email: data.email }) }).catch((reason) => setError(reason instanceof Error ? reason.message : 'Unable to load profile'))
  }, [])

  useEffect(() => {
    if (section !== 'mfa') return
    setError('')
    void api<MfaStatus>('/profile/mfa').then(setMfa).catch((reason) => setError(reason instanceof Error ? reason.message : 'Unable to load MFA settings'))
  }, [section])

  async function saveDetails(event: FormEvent) {
    event.preventDefault(); setError(''); setMessage('')
    try { const data = await api<Profile>('/profile', { method: 'PATCH', body: JSON.stringify(details) }); setProfile(data); setMessage('Profile details updated.') } catch (reason) { setError(reason instanceof Error ? reason.message : 'Unable to update profile') }
  }

  async function changePassword(event: FormEvent) {
    event.preventDefault(); setError(''); setMessage('')
    if (password.new_password !== password.confirm_password) { setError('New passwords do not match.'); return }
    try { await api('/profile/password', { method: 'PATCH', body: JSON.stringify({ current_password: password.current_password, new_password: password.new_password }) }); setPassword({ current_password: '', new_password: '', confirm_password: '' }); setMessage('Password updated successfully.') } catch (reason) { setError(reason instanceof Error ? reason.message : 'Unable to update password') }
  }

  async function enableMfa(event: FormEvent) {
    event.preventDefault(); setError(''); setMessage('')
    try { const data = await api<MfaEnableResponse>('/profile/mfa/enable', { method: 'POST', body: JSON.stringify({ otp }) }); setMfa(data); setProfile((current) => current ? { ...current, mfa_enabled: true, mfa_skipped: false } : current); setRecoveryCodes(data.recovery_codes); setOtp(''); setMessage('MFA enabled. Save these recovery codes now.') } catch (reason) { setError(reason instanceof Error ? reason.message : 'Unable to enable MFA') }
  }

  async function skipMfa() {
    setError(''); setMessage('')
    try { const data = await api<MfaStatus>('/profile/mfa/skip', { method: 'POST' }); setMfa(data); setProfile((current) => current ? { ...current, mfa_skipped: true } : current); setMessage('MFA setup skipped for now. You can enable it here later.') } catch (reason) { setError(reason instanceof Error ? reason.message : 'Unable to skip MFA') }
  }

  const initials = (profile?.full_name ?? user?.full_name ?? 'User').split(/\s+/).filter(Boolean).slice(0, 2).map((part) => part[0]).join('').toUpperCase()
  return <><PageHeader title="Profile" description="Manage your account details, password, and sign-in security." />{(message || error) && <div className={`mb-4 rounded-lg px-3 py-2 text-sm ${error ? 'bg-red-50 text-red-700' : 'bg-emerald-50 text-emerald-700'}`}>{error || message}</div>}<div className="grid max-w-5xl gap-5 lg:grid-cols-[190px_minmax(0,1fr)]"><aside className="rounded-xl border border-slate-200 bg-white p-2"><div className="mb-3 border-b px-3 pb-4 pt-3 text-center"><div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full text-base font-semibold text-white shadow-sm" style={{ background: 'var(--color-primary)' }}>{initials}</div><p className="mt-2 truncate text-sm font-medium text-slate-800">{profile?.full_name ?? user?.full_name}</p><p className="mt-0.5 text-xs text-slate-500">{profile?.role === 'ROOT' ? 'Platform owner' : 'Global admin'}</p></div>{(['Profile', 'Security'] as const).map((group) => <div key={group} className="mb-3"><p className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">{group}</p>{tabs.filter((tab) => tab.group === group).map((tab) => <button key={tab.key} disabled={tab.disabled} onClick={() => setSection(tab.key)} className={`flex h-9 w-full items-center rounded-lg px-3 text-left text-sm transition ${section === tab.key ? 'bg-blue-50 font-medium text-[var(--color-primary)]' : 'text-slate-600 hover:bg-slate-50'} ${tab.disabled ? 'cursor-not-allowed opacity-45' : ''}`}>{tab.label}{tab.disabled && <span className="ml-auto text-[10px]">Soon</span>}</button>)}</div>)}</aside><section className="rounded-xl border border-slate-200 bg-white p-5">{section === 'general' && <GeneralSection details={details} setDetails={setDetails} onSubmit={saveDetails} />}{section === 'notifications' && <EmptySection />}{section === 'security' && <SecuritySection password={password} setPassword={setPassword} onSubmit={changePassword} />}{section === 'mfa' && <MfaSection mfa={mfa} otp={otp} setOtp={setOtp} onEnable={enableMfa} onSkip={skipMfa} recoveryCodes={recoveryCodes} />}</section></div></>
}

function GeneralSection({ details, setDetails, onSubmit }: { details: { full_name: string; email: string }; setDetails: (details: { full_name: string; email: string }) => void; onSubmit: (event: FormEvent) => void }) {
  return <><SectionHeading title="General" description="Update your personal account details." /><form onSubmit={onSubmit} className="max-w-xl space-y-5"><div className="flex items-center gap-4 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-4"><div className="flex h-16 w-16 items-center justify-center rounded-full border border-slate-200 bg-white text-slate-300"><span className="text-xs">Photo</span></div><div><p className="text-sm font-medium text-slate-700">Profile picture</p><p className="mt-0.5 text-xs text-slate-500">Profile picture uploads will be available soon.</p><Button type="button" variant="secondary" size="sm" className="mt-2" disabled>Upload photo · Coming soon</Button></div></div><Field label="Full name"><Input value={details.full_name} onChange={(event) => setDetails({ ...details, full_name: event.target.value })} required /></Field><Field label="Email address"><Input type="email" value={details.email} onChange={(event) => setDetails({ ...details, email: event.target.value })} required /></Field><div className="flex justify-end"><Button>Save details</Button></div></form></>
}

function SecuritySection({ password, setPassword, onSubmit }: { password: { current_password: string; new_password: string; confirm_password: string }; setPassword: (password: { current_password: string; new_password: string; confirm_password: string }) => void; onSubmit: (event: FormEvent) => void }) {
  return <><SectionHeading title="Security" description="Change your password regularly to keep your account protected." /><form onSubmit={onSubmit} className="max-w-md space-y-4"><Field label="Current password"><PasswordInput value={password.current_password} onChange={(event) => setPassword({ ...password, current_password: event.target.value })} required /></Field><Field label="New password"><PasswordInput value={password.new_password} onChange={(event) => setPassword({ ...password, new_password: event.target.value })} required /></Field><Field label="Confirm new password"><PasswordInput value={password.confirm_password} onChange={(event) => setPassword({ ...password, confirm_password: event.target.value })} required /></Field><div className="flex justify-end"><Button>Update password</Button></div></form></>
}

function MfaSection({ mfa, otp, setOtp, onEnable, onSkip, recoveryCodes }: { mfa: MfaStatus | null; otp: string; setOtp: (otp: string) => void; onEnable: (event: FormEvent) => void; onSkip: () => void; recoveryCodes: string[] }) {
  return <><SectionHeading title="Multi-factor authentication" description="Use an authenticator app for an additional sign-in check." />{!mfa && <p className="text-sm text-slate-500">Loading MFA settings…</p>}{mfa?.enabled && <div className="rounded-lg bg-emerald-50 p-4 text-sm text-emerald-800"><Badge tone="success">Enabled</Badge><p className="mt-2">MFA is active for your account.</p></div>}{mfa && !mfa.enabled && <div className="space-y-5"><div className="flex flex-col gap-5 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:flex-row sm:items-center"><div className="flex h-44 w-44 shrink-0 items-center justify-center rounded-lg border bg-white p-2">{mfa.qr_code_data_uri && <img src={mfa.qr_code_data_uri} alt="Scan this QR code with your authenticator app" className="h-full w-full" />}</div><div><h3 className="text-sm font-medium text-slate-800">Register your authenticator app</h3><p className="mt-1 text-xs leading-5 text-slate-500">Scan the QR code with Google Authenticator, Microsoft Authenticator, or another TOTP app.</p><p className="mt-3 break-all rounded bg-white p-2 font-mono text-[10px] text-slate-500">{mfa.otpauth_uri}</p></div></div><form onSubmit={onEnable} className="max-w-sm space-y-3"><Field label="6-digit authenticator code"><Input inputMode="numeric" maxLength={6} pattern="[0-9]{6}" value={otp} onChange={(event) => setOtp(event.target.value.replace(/\D/g, '').slice(0, 6))} placeholder="000000" required /></Field><div className="flex flex-wrap gap-2"><Button disabled={otp.length !== 6}>Enable MFA</Button><Button type="button" variant="secondary" onClick={onSkip}>Skip for now</Button></div></form>{mfa.skipped && <p className="text-xs text-amber-700">MFA is currently skipped. You can complete setup whenever you are ready.</p>}</div>}{recoveryCodes.length > 0 && <div className="mt-5 rounded-xl border border-amber-200 bg-amber-50 p-4"><h3 className="text-sm font-semibold text-amber-900">Save your recovery codes</h3><p className="mt-1 text-xs text-amber-800">These codes are shown once. Store them somewhere safe in case you lose access to your authenticator app.</p><div className="mt-3 grid grid-cols-2 gap-2 rounded-lg bg-white p-3 font-mono text-sm text-slate-700">{recoveryCodes.map((code) => <span key={code}>{code}</span>)}</div></div>}</>
}

function SectionHeading({ title, description }: { title: string; description: string }) { return <div className="mb-5 border-b border-slate-100 pb-4"><h2 className="text-base font-semibold">{title}</h2><p className="mt-1 text-sm text-slate-500">{description}</p></div> }
function EmptySection() { return <><SectionHeading title="Notifications" description="Notification preferences will be available in a future release." /><div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 p-6 text-center text-sm text-slate-500">Notification controls are coming soon.</div></> }
function Field({ label, children }: { label: string; children: React.ReactNode }) { return <label className="block text-xs font-medium text-slate-600">{label}<div className="mt-1">{children}</div></label> }
