import { FieldLabel } from '../../components/ui/FieldLabel'
import { developmentPassword, type PublicConfig } from './publicConfig'
import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api } from '../../core/apiClient'
import { Button } from '../../components/ui/Button'
import { PasswordInput } from '../../components/ui/PasswordInput'


export function InvitationPage() {
  const { token } = useParams(); const navigate = useNavigate(); const [password, setPassword] = useState(''); const [confirm, setConfirm] = useState(''); const [busy, setBusy] = useState(false)
  useEffect(() => { void api<PublicConfig>('/config/public', { suppressToast: true }).then((config) => { const preset = developmentPassword(config); if (preset) { setPassword((current) => current || preset); setConfirm((current) => current || preset) } }).catch(() => undefined) }, [])
  async function submit(event: FormEvent) { event.preventDefault(); if (password !== confirm) return; setBusy(true); try { await api(`/root/schools/invitations/${token}/accept`, { method: 'POST', body: JSON.stringify({ password }) }); navigate('/login') } finally { setBusy(false) } }
  return <main className="flex min-h-screen items-center justify-center bg-slate-100 p-4"><form onSubmit={submit} className="w-full max-w-[380px] rounded-xl border border-slate-200 bg-white p-6 shadow-xl"><p className="text-xs font-semibold uppercase tracking-wider text-[var(--color-primary)]">CampusOS invitation</p><h1 className="mt-2 text-xl font-semibold">Set your Global Admin password</h1><p className="mt-1 text-sm text-slate-500">Choose a password to access your school administration account.</p><div className="mt-5 space-y-4"><FieldLabel className="block text-xs font-medium text-slate-600">Password<PasswordInput className="mt-1" value={password} onChange={(event) => setPassword(event.target.value)} required /></FieldLabel><FieldLabel className="block text-xs font-medium text-slate-600">Confirm password<PasswordInput className="mt-1" value={confirm} onChange={(event) => setConfirm(event.target.value)} required /></FieldLabel><Button fullWidth disabled={busy || password !== confirm}>{busy ? 'Saving...' : 'Set password'}</Button></div></form></main>
}
