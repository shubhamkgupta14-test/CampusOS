import { FieldLabel } from '../../components/ui/FieldLabel'
import { Dropdown } from '../../components/ui/Dropdown'
import { TablePageSkeleton } from '../../components/ui/PageSkeletons'
import { developmentPassword, type PublicConfig } from '../auth/publicConfig'
import { useEffect, useState, type FormEvent } from 'react'
import { UserPlus, Users } from 'lucide-react'
import { api } from '../../core/apiClient'
import { roleLabel } from '../../core/permissions'
import { showToast } from '../../core/Toast'
import { Button } from '../../components/ui/Button'
import { Badge } from '../../components/ui/Badge'
import { Input } from '../../components/ui/Input'
import { PasswordInput } from '../../components/ui/PasswordInput'
import { Modal } from '../../components/ui/Modal'
import { ConfirmForm } from '../../components/ui/ConfirmForm'
import { DataTable } from '../../components/ui/DataTable'

type Account = Record<string, unknown> & { id: string; full_name: string; email: string; role: string; is_active: boolean }
type Slots = { role: string; used: number; limit: number }
export function AccountsPanel() {
 const [failed,setFailed]=useState(false)
 const [data, setData] = useState<{ users: Account[]; slots: Slots[] } | null>(null), [open, setOpen] = useState(false), [editing, setEditing] = useState<Account | null>(null), [busy, setBusy] = useState(false)
 const [config, setConfig] = useState<PublicConfig | null>(null)
 const preset = config ? developmentPassword(config) : ''
 const [form, setForm] = useState({ full_name: '', email: '', role: '', password: '', is_active: true })
 async function load() { setData(await api('/users')) }
 useEffect(() => { void load().catch(() => setFailed(true)); void api<PublicConfig>('/config/public', { suppressToast: true }).then(setConfig).catch(() => undefined) }, [])
 useEffect(() => { if (open && !editing && preset) setForm((current) => ({ ...current, password: current.password || preset })) }, [open, editing, preset])
 function show(role: string, account?: Account) { setEditing(account ?? null); setForm({ full_name: account?.full_name ?? '', email: account?.email ?? '', role, password: account ? '' : preset, is_active: account?.is_active ?? true }); setOpen(true) }
 async function save(event: FormEvent) { event.preventDefault(); if (busy) return; setBusy(true); try { await api(`/users${editing ? `/${editing.id}` : ''}`, { method: editing ? 'PUT' : 'POST', body: JSON.stringify(editing ? { ...form, password: form.password || null } : { full_name: form.full_name, email: form.email, role: form.role, password: form.password }) }); setOpen(false); await load(); showToast('Staff account saved.', 'success') } catch { void load().catch(() => undefined) } finally { setBusy(false) } }
 return <section className="space-y-4"><div><h2 className="flex items-center gap-2 text-base font-semibold"><Users size={18} />School staff users</h2><p className="mt-1 text-xs text-slate-500">Basic includes one account for each staff role. Inactive accounts keep their slot. Staff accounts are separate from teacher records.</p></div>{!data ? failed ? <p className="text-sm text-slate-500">Staff accounts could not be loaded.</p> : <TablePageSkeleton header={false} columns={4} rows={5} /> : <><div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">{data.slots.map((slot) => <div key={slot.role} className="rounded-xl border bg-white p-4"><div className="flex items-center justify-between gap-2"><h3 className="text-sm font-medium">{roleLabel(slot.role)}</h3><Badge tone={slot.used ? 'neutral' : 'success'}>{slot.used}/{slot.limit}</Badge></div><Button size="sm" variant="secondary" className="mt-3" disabled={slot.used >= slot.limit} onClick={() => show(slot.role)}><UserPlus size={13} className="mr-1" />Create</Button></div>)}</div><DataTable rows={data.users} onRowClick={(account) => show(account.role, account)} onEdit={(account) => show(account.role, account)} columns={[{ key: 'full_name', label: 'Name' }, { key: 'email', label: 'Email' }, { key: 'role', label: 'Role', render: (row) => roleLabel(row.role) }, { key: 'is_active', label: 'Status', render: (row) => row.is_active ? 'Active' : 'Inactive' }]} /></>}
 <Modal open={open} title={editing ? 'Edit staff user' : 'Create staff user'} size="lg" onClose={() => { if (!busy) setOpen(false) }}><ConfirmForm confirm={!!editing} onSubmit={(event) => void save(event)} className="space-y-4"><fieldset disabled={busy} className="grid gap-4 sm:grid-cols-2"><FieldLabel className="text-xs text-slate-600">Full name<Input required minLength={2} maxLength={160} value={form.full_name} onChange={(event) => setForm({ ...form, full_name: event.target.value })} /></FieldLabel><FieldLabel className="text-xs text-slate-600">Email<Input required type="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} /></FieldLabel>{editing ? <div className="text-xs text-slate-600">Role<div className="mt-2"><Badge>{roleLabel(editing.role)}</Badge></div><p className="mt-2 text-xs text-slate-500">Role is fixed after creation.</p></div> : <FieldLabel className="text-xs text-slate-600">Role<Dropdown aria-label="Staff role" className="mt-1 h-9 w-full rounded-lg border bg-white px-2 text-sm" value={form.role} onChange={(event) => setForm({ ...form, role: event.target.value })}>{data?.slots.map((slot) => <option key={slot.role} value={slot.role} disabled={slot.used >= slot.limit}>{roleLabel(slot.role)} ({slot.used}/{slot.limit})</option>)}</Dropdown></FieldLabel>}<FieldLabel className="text-xs text-slate-600">{editing ? 'New temporary password (optional)' : 'Temporary password'}<PasswordInput required={!editing} minLength={8} maxLength={128} value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} /></FieldLabel>{editing && <FieldLabel className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.is_active} onChange={(event) => setForm({ ...form, is_active: event.target.checked })} />Account active</FieldLabel>}</fieldset><p className="text-xs text-slate-500">The user sets their own password and completes the normal MFA flow when required by the environment.</p><div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancel</Button><Button disabled={busy}>{busy ? 'Saving...' : 'Save user'}</Button></div></ConfirmForm></Modal></section>
}
