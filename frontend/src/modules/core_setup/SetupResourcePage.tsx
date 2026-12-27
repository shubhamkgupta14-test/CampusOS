import { Plus } from 'lucide-react'
import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { api } from '../../core/apiClient'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { DataTable, type Column } from '../../components/ui/DataTable'
import { Input } from '../../components/ui/Input'
import { Modal } from '../../components/ui/Modal'
import { PageHeader } from '../../components/ui/PageHeader'
import { RecordDetailDrawer } from '../../components/ui/RecordDetailDrawer'

type Row = Record<string, unknown> & { id: string }
type Config = { resource: 'sessions' | 'classes' | 'sections' | 'subjects'; title: string; fields: { key: string; label: string; type?: string }[]; columns: Column<Row>[] }
const configs: Record<string, Config> = {
  sessions: { resource: 'sessions', title: 'Academic sessions', fields: [{ key: 'name', label: 'Session name' }, { key: 'start_date', label: 'Start date', type: 'date' }, { key: 'end_date', label: 'End date', type: 'date' }], columns: [{ key: 'name', label: 'Session' }, { key: 'start_date', label: 'Starts' }, { key: 'end_date', label: 'Ends' }, { key: 'is_active', label: 'Status', render: (row) => <Badge tone={row.is_active ? 'success' : 'neutral'}>{row.is_active ? 'ACTIVE' : 'INACTIVE'}</Badge> }] },
  classes: { resource: 'classes', title: 'Classes', fields: [{ key: 'name', label: 'Class name' }], columns: [{ key: 'name', label: 'Class' }] },
  sections: { resource: 'sections', title: 'Sections', fields: [{ key: 'class_id', label: 'Class', type: 'class' }, { key: 'name', label: 'Section name' }], columns: [{ key: 'name', label: 'Section' }, { key: 'class_name', label: 'Class' }, { key: 'class_teacher', label: 'Class teacher' }] },
  subjects: { resource: 'subjects', title: 'Subjects', fields: [{ key: 'name', label: 'Subject name' }, { key: 'code', label: 'Code' }], columns: [{ key: 'code', label: 'Code' }, { key: 'name', label: 'Subject' }] },
}

export function SetupResourcePage({ resource }: { resource: keyof typeof configs }) {
  const config = configs[resource]; const [rows, setRows] = useState<Row[]>([]); const [classes, setClasses] = useState<Row[]>([]); const [selected, setSelected] = useState<Row | null>(null); const [editing, setEditing] = useState<Row | null>(null); const [open, setOpen] = useState(false); const [form, setForm] = useState<Record<string, string>>({}); const [error, setError] = useState('')
  const load = useCallback(async () => { const loaded = await api<Row[]>(`/school/setup/${config.resource}`); if (resource === 'sections') { const [classRows, teachers] = await Promise.all([api<Row[]>('/school/setup/classes'), api<Row[]>('/school/teachers')]); setClasses(classRows); setRows(loaded.map((row) => ({ ...row, class_name: String(classRows.find((item) => item.id === row.class_id)?.name ?? 'Unknown'), class_teacher: String(teachers.find((item) => item.assigned_section_id === row.id)?.full_name ?? 'Not assigned') }))) } else setRows(loaded) }, [config.resource, resource])
  useEffect(() => { void load() }, [load])
  function show(row?: Row) { setEditing(row ?? null); setForm(row ? Object.fromEntries(config.fields.map((field) => [field.key, String(row[field.key] ?? '')])) : {}); setOpen(true) }
  async function save(event: FormEvent) { event.preventDefault(); setError(''); const payload = Object.fromEntries(config.fields.map((field) => [field.key, field.type === 'number' ? Number(form[field.key] ?? 0) : form[field.key]])); try { await api(`/school/setup/${resource}${editing ? `/${editing.id}` : ''}`, { method: editing ? 'PUT' : 'POST', body: JSON.stringify(payload) }); setOpen(false); await load() } catch (reason) { setError(reason instanceof Error ? reason.message : 'Unable to save') } }
  async function activate(row: Row) { await api(`/school/setup/sessions/${row.id}/activate`, { method: 'POST' }); await load() }
  async function remove(row: Row) { await api(`/school/setup/${resource}/${row.id}`, { method: 'DELETE' }); setSelected(null); await load() }
  return <><PageHeader title={config.title} description="Click any row to view its details" action={<Button onClick={() => show()}><Plus size={16} className="mr-1.5" />Add</Button>} /><DataTable rows={rows} columns={config.columns} onRowClick={setSelected} /><RecordDetailDrawer open={!!selected} title={String(selected?.name ?? '')} onClose={() => setSelected(null)} onEdit={() => { if (selected) show(selected); setSelected(null) }} onDelete={() => { if (selected) void remove(selected) }}><dl className="space-y-3">{selected && config.fields.map((field) => <div key={field.key}><dt className="text-xs font-medium text-slate-500">{field.label}</dt><dd className="mt-1 text-sm">{String(selected[field.key] ?? 'â€”')}</dd></div>)}</dl>{resource === 'sessions' && selected && !selected.is_active && <Button className="mt-5" onClick={() => activate(selected)}>Mark active</Button>}</RecordDetailDrawer><Modal open={open} title={`${editing ? 'Edit' : 'Add'} ${config.title.toLowerCase()}`} onClose={() => setOpen(false)}><form onSubmit={save} className="space-y-4">{config.fields.map((field) => <label key={field.key} className="block text-xs font-medium text-slate-600">{field.label}{field.type === 'class' ? <select required value={form[field.key] ?? ''} onChange={(e) => setForm({ ...form, [field.key]: e.target.value })} className="mt-1 h-9 w-full rounded-lg border px-3 text-sm"><option value="">Select class</option>{classes.map((item) => <option value={item.id} key={item.id}>{String(item.name)}</option>)}</select> : <Input className="mt-1" required type={field.type ?? 'text'} value={form[field.key] ?? ''} onChange={(e) => setForm({ ...form, [field.key]: e.target.value })} />}</label>)}{error && <p className="text-xs text-red-600">{error}</p>}<div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancel</Button><Button>Save</Button></div></form></Modal></>
}


