import { TablePageSkeleton } from '../../components/ui/PageSkeletons'
import { useEffect, useState, type FormEvent } from 'react'
import { api } from '../../core/apiClient'
import { usePermissions } from '../../core/permissions'
import { PageHeader } from '../../components/ui/PageHeader'
import { DataTable } from '../../components/ui/DataTable'
import { Modal } from '../../components/ui/Modal'
import { ConfirmForm } from '../../components/ui/ConfirmForm'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Badge } from '../../components/ui/Badge'

export type SchoolEvent = Record<string, unknown> & { id: string; title: string; description: string; start_date: string; end_date: string; is_holiday: boolean; location: string }
const empty = { title: '', description: '', start_date: '', end_date: '', is_holiday: false, location: '' }
export function EventsPage() {
 const [pageLoading,setPageLoading] = useState(true)
 const { canWrite } = usePermissions()
 const [rows, setRows] = useState<SchoolEvent[]>([]), [form, setForm] = useState(empty), [editing, setEditing] = useState<SchoolEvent | null>(null), [selected, setSelected] = useState<SchoolEvent | null>(null), [open, setOpen] = useState(false), [busy, setBusy] = useState(false)
 async function load() { setRows(await api('/school/events')) }
 useEffect(() => { void load().catch(() => undefined).finally(() => setPageLoading(false)) }, [])
 async function save(e: FormEvent) { e.preventDefault(); setBusy(true); try { await api(`/school/events${editing ? `/${editing.id}` : ''}`, { method: editing ? 'PUT' : 'POST', body: JSON.stringify(form) }); setOpen(false); await load() } catch { /* Shared toast */ } finally { setBusy(false) } }

 if (pageLoading) return <TablePageSkeleton columns={5} />
 return <><PageHeader title="Events & Holidays" description="Academic calendar, school events and attendance holidays." action={canWrite('events') ? <Button onClick={() => { setEditing(null); setForm(empty); setOpen(true) }}>Add event</Button> : undefined} /><DataTable rows={rows} columns={[{key:'title',label:'Title'}, {key:'start_date',label:'From'}, {key:'end_date',label:'To'}, {key:'is_holiday',label:'Type',render:r=><Badge tone={r.is_holiday ? 'neutral' : 'info'}>{r.is_holiday ? 'Holiday' : 'Event'}</Badge>}, {key:'location',label:'Location'}]} onRowClick={setSelected} onEdit={canWrite('events') ? row => {setEditing(row);setForm({title:row.title,description:row.description,start_date:row.start_date,end_date:row.end_date,is_holiday:row.is_holiday,location:row.location});setOpen(true)} : undefined} onDelete={canWrite('events') ? row => {void api(`/school/events/${row.id}`, {method:'DELETE'}).then(load).catch(()=>undefined)} : undefined} /><Modal open={!!selected} title={selected?.title ?? 'Event'} onClose={()=>setSelected(null)}><p className="text-sm">{selected?.start_date} — {selected?.end_date}</p><p className="mt-3 whitespace-pre-wrap text-sm text-slate-600">{selected?.description}</p><p className="mt-3 text-xs text-slate-500">{selected?.location}</p></Modal><Modal open={open} title={editing ? 'Edit event' : 'Add event'} onClose={()=>setOpen(false)}><ConfirmForm confirm={!!editing} onSubmit={e=>void save(e)} className="space-y-4"><label className="block text-xs">Title<Input required value={form.title} maxLength={160} onChange={e=>setForm({...form,title:e.target.value})}/></label><div className="grid grid-cols-2 gap-3">{(['start_date','end_date'] as const).map(key=><label className="text-xs" key={key}>{key==='start_date'?'Start date':'End date'}<Input required type="date" min={key==='end_date'?form.start_date:undefined} value={form[key]} onChange={e=>setForm({...form,[key]:e.target.value})}/></label>)}</div><label className="block text-xs">Description<textarea className="mt-1 w-full rounded-lg border p-2" value={form.description} maxLength={2000} onChange={e=>setForm({...form,description:e.target.value})}/></label><label className="block text-xs">Location<Input value={form.location} onChange={e=>setForm({...form,location:e.target.value})}/></label><label className="flex gap-2 text-sm"><input type="checkbox" checked={form.is_holiday} onChange={e=>setForm({...form,is_holiday:e.target.checked})}/>School holiday (attendance closed)</label><div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={()=>setOpen(false)}>Cancel</Button><Button disabled={busy}>Save</Button></div></ConfirmForm></Modal></>
}
