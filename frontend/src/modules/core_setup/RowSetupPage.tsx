import { TablePageSkeleton } from '../../components/ui/PageSkeletons'
import { Badge } from '../../components/ui/Badge'
import { usePermissions } from '../../core/permissions'
import { School, Layers } from 'lucide-react'
import { StatCard } from '../../components/ui/StatCard'
import { SetupDetails } from './SetupDetails'
import { ConfirmForm } from '../../components/ui/ConfirmForm'
import { useEffect, useState, type FormEvent } from 'react'
import { api } from '../../core/apiClient'
import { showToast } from '../../core/Toast'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Modal } from '../../components/ui/Modal'
import { DataTable } from '../../components/ui/DataTable'
import { PageHeader } from '../../components/ui/PageHeader'
type Row = Record<string, unknown> & { id: string; name: string; code?: string; class_id?: string; section_id?: string; section?: string }
export function RowSetupPage({ resource }: { resource: 'classes' | 'subjects' }) {
 const [pageLoading,setPageLoading] = useState(true)
  const { canWrite } = usePermissions()
 const [rows, setRows] = useState<Row[]>([]); const [details, setDetails] = useState<Row | null>(null); const [open, setOpen] = useState(false); const [editing, setEditing] = useState<Row | null>(null); const [drafts, setDrafts] = useState([{ name: '', code: '', section: '' }]); const [busy, setBusy] = useState(false)
 async function load() { const data = await api<Row[]>(`/school/setup/${resource}`); if (resource === 'classes') { const [sections, teachers] = await Promise.all([api<Array<{ id: string; class_id: string; name: string }>>('/school/setup/sections'), api<{ class_teachers: Array<{ assigned_section_id: string; full_name: string }> }>('/school/lookups').then((data) => data.class_teachers)]); setRows(data.flatMap((row) => { const matches = sections.filter((s) => s.class_id === row.id); return matches.length ? matches.map((s) => ({ ...row, id: s.id, class_id: row.id, section_id: s.id, section: s.name, teacher: teachers.find((t) => t.assigned_section_id === s.id)?.full_name ?? '-' })) : [{ ...row, class_id: row.id, section: '', teacher: '-' }] })) } else setRows(data) }
 useEffect(() => { setPageLoading(true); void load().catch(() => undefined).finally(() => setPageLoading(false)) }, [resource]) // eslint-disable-line react-hooks/exhaustive-deps
 function show(row?: Row) { setEditing(row ?? null); setDrafts([{ name: row?.name ?? '', code: row?.code ?? '', section: row?.section ?? '' }]); setOpen(true) }
 async function save(event: FormEvent) {
  event.preventDefault(); if (busy) return; setBusy(true)
  try {
   const knownClasses = resource === 'classes' ? await api<Row[]>('/school/setup/classes') : []
   const knownSections = resource === 'classes' ? await api<Array<{ class_id: string; name: string }>>('/school/setup/sections') : []
   const normalize = (value: string) => value.trim().toLowerCase()
   for (const draft of drafts) {
    const name = draft.name.trim()
    const section = draft.section.trim()
    if (!name) { showToast('Enter a name for every row.'); return }
    if (resource === 'classes' && !editing && !section) { showToast('Section is required when adding a class.'); return }
    const existing = resource === 'classes' && !editing ? knownClasses.find((item) => normalize(item.name) === normalize(name)) : undefined
    const row = existing ?? await api<Row>(`/school/setup/${resource}${editing ? `/${editing.class_id ?? editing.id}` : ''}`, { method: editing ? 'PUT' : 'POST', body: JSON.stringify(resource === 'subjects' ? { name, code: draft.code.trim() } : { name }) })
    if (resource === 'classes') {
     if (!existing && !editing) knownClasses.push(row)
     if (editing?.section_id) {
      if (section) await api(`/school/setup/sections/${editing.section_id}`, { method: 'PUT', body: JSON.stringify({ class_id: row.id, name: section }) }); else await api(`/school/setup/sections/${editing.section_id}?keep_class=true`, { method: 'DELETE' })
     } else if (section && !knownSections.some((item) => item.class_id === row.id && normalize(item.name) === normalize(section))) {
      await api('/school/setup/sections', { method: 'POST', body: JSON.stringify({ class_id: row.id, name: section }) })
      knownSections.push({ class_id: row.id, name: section })
     }
    }
   }
   setOpen(false); await load()
  } catch { /* API failures are displayed by the shared toast handler. */ }
  finally { setBusy(false) }
 }
 async function remove(row: Row) { await api(row.section_id ? `/school/setup/sections/${row.section_id}` : `/school/setup/${resource}/${row.class_id ?? row.id}`, { method: 'DELETE' }); await load() }

 if (pageLoading) return <TablePageSkeleton columns={resource === 'classes' ? 3 : 2} variant={resource === 'classes' ? 'classes' : 'subjects'} />
 return <><PageHeader title={resource === 'classes' ? 'Classes & sections' : 'Subjects'} action={canWrite(resource) ? <Button onClick={() => show()}>Add {resource === 'classes' ? 'class' : 'subject'}</Button> : undefined} />{resource === 'classes' && <div className="mb-5 grid gap-3 sm:grid-cols-2"><StatCard label="Classes" value={new Set(rows.map((row) => row.class_id)).size} icon={School} tone={0} /><StatCard label="Sections" value={rows.filter((row) => row.section_id).length} icon={Layers} tone={1} /></div>}<DataTable key={resource} rows={rows} searchable={resource !== 'classes'} filtersEnabled={resource !== 'subjects'} columns={resource === 'classes' ? [{ key: 'name', label: 'Class', filter: true }, { key: 'section', label: 'Section', render: (row) => <Badge>{row.section || '-'}</Badge> }, { key: 'teacher', label: 'Class teacher' }] : [{ key: 'name', label: 'Subject' }, { key: 'code', label: 'Subject code', filter: true, render: (row) => <Badge>{row.code}</Badge> }]} onRowClick={setDetails} onEdit={canWrite(resource) ? show : undefined} onDelete={canWrite(resource) ? (row) => void remove(row).catch(() => undefined) : undefined} /><Modal size={resource === 'classes' ? 'lg' : 'md'} open={!!details} title={details ? `${resource === 'classes' ? 'Class ' : ''}${details.name}${details.section ? `/${details.section}` : ''}` : ''} onClose={() => setDetails(null)}>{details && (resource === 'classes' ? <SetupDetails resource="classes" id={details.class_id ?? details.id} sectionId={details.section_id} /> : <p className="text-sm">Subject code: {details.code || '-'}</p>)}</Modal><Modal open={open} title={`${editing ? 'Edit' : 'Add'} ${resource === 'classes' ? 'class' : 'subject'}`} onClose={() => setOpen(false)} size="lg"><ConfirmForm confirm={!!editing} onSubmit={(e) => void save(e).catch(() => undefined)} className="space-y-4">{drafts.map((draft, index) => <div className="grid grid-cols-2 gap-3" key={index}><label className="text-xs">{resource === 'classes' ? 'Class name' : 'Subject name'}<Input required value={draft.name} onChange={(e) => setDrafts(drafts.map((d, i) => i === index ? { ...d, name: e.target.value } : d))} /></label><label className="text-xs">{resource === 'classes' ? (editing ? 'Section (optional)' : 'Section') : 'Code'}<Input required={resource === 'subjects' || !editing} value={resource === 'classes' ? draft.section : draft.code} onChange={(e) => setDrafts(drafts.map((d, i) => i === index ? { ...d, [resource === 'classes' ? 'section' : 'code']: e.target.value } : d))} /></label></div>)}{!editing && <Button type="button" variant="secondary" onClick={() => setDrafts([...drafts, { name: '', code: '', section: '' }])}>Add row</Button>}<div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancel</Button><Button disabled={busy}>{busy ? 'Saving...' : 'Save'}</Button></div></ConfirmForm></Modal></>
}
