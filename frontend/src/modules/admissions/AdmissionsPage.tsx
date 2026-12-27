import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../../core/apiClient'
import { DataTable } from '../../components/ui/DataTable'
import { Modal } from '../../components/ui/Modal'
import { Input } from '../../components/ui/Input'
import { Button } from '../../components/ui/Button'
import { PageHeader } from '../../components/ui/PageHeader'
type Application = Record<string, unknown> & { id: string; full_name: string; guardian_name: string; guardian_phone: string; status: string }
export function AdmissionsPage() {
 const [rows, setRows] = useState<Application[]>([]); const [selected, setSelected] = useState<Application | null>(null); const [open, setOpen] = useState(false); const [form, setForm] = useState({ full_name: '', guardian_name: '', guardian_phone: '' }); const navigate = useNavigate()
 async function load() { setRows(await api<Application[]>('/school/admissions')) }
 useEffect(() => { void load() }, [])
 async function save(event: FormEvent) { event.preventDefault(); await api('/school/admissions', { method: 'POST', body: JSON.stringify(form) }); setOpen(false); await load() }
 const next: Record<string, string> = { INQUIRY: 'APPLICATION', APPLICATION: 'DOCUMENT_CHECK', DOCUMENT_CHECK: 'APPROVED' }
 async function advance() { if (!selected) return; await api(`/school/admissions/${selected.id}`, { method: 'PATCH', body: JSON.stringify({ status: next[selected.status], documents_checked: selected.status === 'DOCUMENT_CHECK' }) }); setSelected(null); await load() }
 return <><PageHeader title="Admissions" description="Inquiry → Application → Document check → Approval → Enrollment" action={<Button onClick={() => setOpen(true)}>New inquiry</Button>} /><DataTable rows={rows} columns={[{ key: 'full_name', label: 'Applicant' }, { key: 'guardian_name', label: 'Guardian' }, { key: 'guardian_phone', label: 'Phone' }, { key: 'status', label: 'Stage' }]} onRowClick={setSelected} /><Modal open={!!selected} title={selected?.full_name ?? ''} onClose={() => setSelected(null)}><p className="text-sm">Guardian: {selected?.guardian_name} · {selected?.guardian_phone}</p><p className="mt-3 text-sm">Stage: {selected?.status}</p>{selected && next[selected.status] && <Button className="mt-4" onClick={() => void advance()}>{selected.status === 'DOCUMENT_CHECK' ? 'Confirm documents checked and approve' : `Continue to ${next[selected.status].toLowerCase().replace('_', ' ')}`}</Button>}{selected?.status === 'APPROVED' && <Button className="mt-4" onClick={() => navigate(`/students?enroll=${selected.id}`)}>Enroll student</Button>}{selected?.status === 'ENROLLED' && <p className="mt-4 text-sm text-emerald-700">Enrolled. Manage this record in Students.</p>}</Modal><Modal open={open} title="New inquiry" onClose={() => setOpen(false)}><form onSubmit={(e) => void save(e)} className="space-y-4">{Object.entries(form).map(([key, value]) => <label key={key} className="block text-xs capitalize">{key.replaceAll('_', ' ')}<Input required value={value} onChange={(e) => setForm({ ...form, [key]: e.target.value })} /></label>)}<div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancel</Button><Button>Save inquiry</Button></div></form></Modal></>
}
