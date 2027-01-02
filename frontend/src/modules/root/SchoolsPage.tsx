import { FieldLabel } from '../../components/ui/FieldLabel'
import { Dropdown } from '../../components/ui/Dropdown'
import { TablePageSkeleton } from '../../components/ui/PageSkeletons'
import { loadSchools } from './schoolList'
import { Check, Copy, Plus } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import { api } from '../../core/apiClient'
import { type ThemeKey } from '../../core/ThemeProvider'
import { Badge, StatusBadge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { DataTable } from '../../components/ui/DataTable'
import { Input } from '../../components/ui/Input'
import { Modal } from '../../components/ui/Modal'
import { PageHeader } from '../../components/ui/PageHeader'
import { ThemePicker } from '../../components/ui/ThemePicker'
import type { SchoolRecord } from './types'

export function SchoolsPage() {
 const [pageLoading,setPageLoading] = useState(true)
  const [schools, setSchools] = useState<SchoolRecord[]>([])
  const [invite, setInvite] = useState<SchoolRecord | null>(null)
  const [selected, setSelected] = useState<SchoolRecord | null>(null)
  const [open, setOpen] = useState(false)
  const [form, setForm] = useState({ school_code: '', name: '', board_type:'', bundle_code: 'BASIC', theme_preset: 'ocean_blue' as ThemeKey, admin_name: '', admin_email: '', add_on_modules: [] as string[] })
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)

  async function load() { setSchools(await loadSchools()) }
  useEffect(() => { void load().catch(() => undefined).finally(() => setPageLoading(false)) }, [])

  async function resendInvite() {
    if (!selected) return
    const result = await api<{ invitation_link: string; expires_at: string; admin_email: string }>(`/root/schools/${selected.school_code}/resend-invitation`, { method: 'POST' })
    setSelected(null)
    setCopied(false)
    setInvite({ ...selected, invitation_link: result.invitation_link.startsWith('http') ? result.invitation_link : `${window.location.origin}${result.invitation_link}`, invitation_expires_at: result.expires_at, admin_email: result.admin_email, invitation_status: 'PENDING' })
    void load().catch(() => undefined)
  }

  async function submit(event: FormEvent) {
    event.preventDefault(); setError('')
    try {
      const created = await api<SchoolRecord>('/root/schools', { method: 'POST', body: JSON.stringify(form) })
      setOpen(false)
      setCopied(false)
      setInvite({ ...created, invitation_link: created.invitation_link?.startsWith('http') ? created.invitation_link : `${window.location.origin}${created.invitation_link ?? ''}` })
      setForm({ school_code: '', name: '', board_type:'', bundle_code: 'BASIC', theme_preset: 'ocean_blue', admin_name: '', admin_email: '', add_on_modules: [] })
      void load().catch(() => undefined)
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Unable to create school') }
  }

 if (pageLoading) return <TablePageSkeleton columns={4} />

  return <>
    <PageHeader title="Schools" description="Create and inspect school tenants" action={<Button onClick={() => { setMessage(''); setError(''); setOpen(true) }}><Plus size={16} className="mr-1.5" />Create school</Button>} />
    {message && <p className="mb-4 rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-700">{message}</p>}
    <DataTable rows={schools} filters={[{ key: 'bundle', label: 'Bundle', value: (row) => row.bundle_code }, { key: 'invitation', label: 'Invitation', value: (row) => row.invitation_status ?? '-' }]} onRowClick={setSelected} columns={[{ key: 'school_code', label: 'School ID' }, { key: 'name', label: 'Name' }, { key: 'admin_email', label: 'Owner / Global Admin' }, { key: 'status', label: 'Status', render: (row) => <Badge tone={row.status === 'ACTIVE' ? 'success' : 'danger'}>{row.status}</Badge> }]} />
    <Modal open={!!selected} title={selected?.name ?? 'School details'} onClose={() => setSelected(null)} size="md">
      {selected && <div className="space-y-5">
        <div className="flex flex-wrap gap-2"><Badge tone={selected.status === 'ACTIVE' ? 'success' : 'danger'}>{selected.status}</Badge><Badge tone="info">{selected.bundle_code} bundle</Badge></div>
        <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2 text-sm"><div><dt className="text-xs text-slate-500">School ID</dt><dd className="mt-1 font-medium">{selected.school_code}</dd></div><div><dt className="text-xs text-slate-500">Created</dt><dd className="mt-1 font-medium">{new Date(selected.created_at).toLocaleString()}</dd></div></dl>
        <section className="rounded-lg border border-slate-200 bg-slate-50 p-4"><p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Global Admin</p><p className="mt-1 text-sm text-slate-700">{selected.admin_email ?? 'No Global Admin recorded'}</p><p className="mt-1 text-xs text-slate-500"><StatusBadge>{selected.invitation_status === 'ACCEPTED' ? 'Invitation accepted' : selected.invitation_status === 'EXPIRED' ? 'Invitation expired' : 'Invitation not accepted yet'}</StatusBadge></p>{selected.invitation_status !== 'ACCEPTED' && <Button size="sm" variant="secondary" className="mt-3" onClick={() => void resendInvite()}>Resend invitation</Button>}</section>
        <section className="rounded-lg border border-slate-200 p-4"><p className="text-xs font-semibold uppercase tracking-wide text-slate-500">School information</p><dl className="mt-3 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2"><Info label="Teachers" value={selected.teacher_count} /><Info label="Students" value={selected.student_count} /><Info label="Classes" value={selected.class_count} /><Info label="Current session" value={selected.current_academic_session} /></dl></section>
      </div>}
    </Modal>
    <Modal open={!!invite} title="Global Admin invitation" onClose={() => setInvite(null)} size="md">{invite && <div className="space-y-4"><p className="text-sm text-slate-600">Share this secure invitation with the Global Admin. It expires at {invite.invitation_expires_at ? new Date(invite.invitation_expires_at).toLocaleString() : 'the configured expiry time'}.</p><div className="flex items-center gap-2 rounded-lg border bg-slate-50 p-2"><span className="min-w-0 flex-1 break-all px-1 text-sm">{invite.invitation_link}</span><button type="button" aria-label="Copy invitation link" title="Copy invitation link" className="shrink-0 rounded-md p-2 text-slate-500 hover:bg-white hover:text-slate-900" onClick={() => { if (invite.invitation_link) void navigator.clipboard.writeText(invite.invitation_link).then(() => setCopied(true)) }}>{copied ? <Check size={16} className="text-emerald-600" /> : <Copy size={16} />}</button></div>{copied && <p className="text-xs text-emerald-600">Invitation link copied.</p>}{invite.temporary_password && <p className="text-xs text-slate-500">Development temporary password: <strong>{invite.temporary_password}</strong></p>}<div className="flex justify-end"><Button onClick={() => setInvite(null)}>Close</Button></div></div>}</Modal>
    <Modal open={open} title="Create school" onClose={() => setOpen(false)} size="lg"><form onSubmit={submit} className="space-y-5"><div className="grid gap-4 md:grid-cols-2"><Field label="School ID"><Input value={form.school_code} onChange={(e) => setForm({ ...form, school_code: e.target.value.toUpperCase() })} required /></Field><Field label="School name"><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required /></Field><Field label="Bundle"><Dropdown required className="h-9 w-full rounded-lg border px-3 text-sm" value={form.bundle_code} onChange={(e) => setForm({ ...form, bundle_code: e.target.value })}><option>BASIC</option><option>GROWTH</option><option>FULL</option></Dropdown></Field><Field label="School board"><Dropdown className="h-9 w-full rounded-lg border px-3 text-sm" value={form.board_type} onChange={e=>setForm({...form,board_type:e.target.value})}><option value="">Select board</option>{['CBSE','ICSE / ISC','State Board','IB','Cambridge','Other'].map(board=><option key={board}>{board}</option>)}</Dropdown></Field><Field label="Admin name"><Input value={form.admin_name} onChange={(e) => setForm({ ...form, admin_name: e.target.value })} required /></Field><Field label="Admin email"><Input type="email" value={form.admin_email} onChange={(e) => setForm({ ...form, admin_email: e.target.value })} required /></Field></div><div><p className="mb-2 text-xs font-medium text-slate-600">School theme <span className="text-rose-600">*</span></p><ThemePicker value={form.theme_preset} onChange={(theme_preset) => setForm({ ...form, theme_preset })} /></div><div><p className="mb-2 text-xs font-medium text-slate-600">Optional add-ons</p><div className="flex flex-wrap gap-3">{['LIBRARY', 'TRANSPORT', 'HOSTEL', 'CLINIC', 'INVENTORY'].map((code) => <FieldLabel key={code} className="flex items-center gap-2 text-xs"><input type="checkbox" checked={form.add_on_modules.includes(code)} onChange={(e) => setForm({ ...form, add_on_modules: e.target.checked ? [...form.add_on_modules, code] : form.add_on_modules.filter((item) => item !== code) })} />{code}</FieldLabel>)}</div></div>{error && <p className="text-xs text-red-600">{error}</p>}<div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancel</Button><Button>Create school</Button></div></form></Modal>
  </>
}
function Info({ label, value }: { label: string; value?: number | string | null }) { return <div><dt className="text-xs text-slate-500">{label}</dt><dd className="mt-1">{value || 'Not setup yet'}</dd></div> }
function Field({ label, children }: { label: string; children: React.ReactNode }) { return <FieldLabel className="block text-xs font-medium text-slate-600">{label}<div className="mt-1">{children}</div></FieldLabel> }
