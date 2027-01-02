import { FieldLabel } from '../../components/ui/FieldLabel'
import { TablePageSkeleton } from '../../components/ui/PageSkeletons'
import { SubjectDetails } from './SubjectDetails'
import { Badge, ClassBadge } from '../../components/ui/Badge'
import { usePermissions } from '../../core/permissions'
import { School, Layers, Trash2 } from 'lucide-react'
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
 const [subjectOptions,setSubjectOptions]=useState<Array<{id:string;name:string;code:string}>>([]),[sessionId,setSessionId]=useState(''),[assignments,setAssignments]=useState<Record<string,string[]>>({})
 const [rows, setRows] = useState<Row[]>([]); const [details, setDetails] = useState<Row | null>(null); const [open, setOpen] = useState(false); const [editing, setEditing] = useState<Row | null>(null); const [drafts, setDrafts] = useState([{ name: '', code: '', section: '', subject_ids:[] as string[] }]); const [busy, setBusy] = useState(false)
 async function load(signal?:AbortSignal) { if(resource==='classes'&&canWrite('classes')){const [subs,sessions]=await Promise.all([api<Array<{id:string;name:string;code:string}>>('/school/setup/subjects',{signal}),api<Array<{id:string;is_active:boolean;end_date:string}>>('/school/setup/sessions',{signal})]);if(signal?.aborted)return;setSubjectOptions(subs);const active=sessions.find(item=>item.is_active&&item.end_date>=new Date().toLocaleDateString('en-CA'));setSessionId(active?.id??'');if(active){const values=await api<Array<{class_id:string;subject_ids:string[]}>>(`/school/setup/classes/subject-assignments?academic_session_id=${active.id}`,{signal});if(signal?.aborted)return;setAssignments(Object.fromEntries(values.map(v=>[v.class_id,v.subject_ids])))}} const data=await api<Row[]>(`/school/setup/${resource === 'classes' ? 'classes/overview' : 'subjects'}`,{signal}); if(!signal?.aborted)setRows(data) }
 useEffect(() => { const controller=new AbortController();setPageLoading(true);void load(controller.signal).catch(()=>undefined).finally(()=>{if(!controller.signal.aborted)setPageLoading(false)});return()=>controller.abort() }, [resource]) // eslint-disable-line react-hooks/exhaustive-deps
 function show(row?: Row) { setEditing(row ?? null); setDrafts([{ name: row?.name ?? '', code: row?.code ?? '', section: row?.section ?? '', subject_ids:row?assignments[row.class_id??row.id]??[]:[] }]); setOpen(true) }
 async function save(event: FormEvent) {
  event.preventDefault(); if (busy) return; setBusy(true)
  try {
   const knownClasses = resource === 'classes' ? await api<Row[]>('/school/setup/classes') : []
   const knownSections = resource === 'classes' ? await api<Array<{ class_id: string; name: string }>>('/school/setup/sections') : []
   const normalize = (value: string) => value.trim().toLowerCase()
   const chosenSubjects=(name:string)=>[...new Set(drafts.filter(row=>normalize(row.name)===normalize(name)).flatMap(row=>row.subject_ids))]
   for (const draft of drafts) {
    const name = draft.name.trim()
    const section = draft.section.trim()
    if (!name) { showToast('Enter a name for every row.'); return }
    if (resource === 'classes' && !editing && !section) { showToast('Section is required when adding a class.'); return }
    const existing = resource === 'classes' && !editing ? knownClasses.find((item) => normalize(item.name) === normalize(name)) : undefined
    const row = existing ?? await api<Row>(`/school/setup/${resource}${editing ? `/${editing.class_id ?? editing.id}` : ''}`, { method: editing ? 'PUT' : 'POST', body: JSON.stringify(resource === 'subjects' ? { name, code: draft.code.trim() } : { name }) })
    if (resource === 'classes') {
     if(sessionId)await api(`/school/setup/classes/${row.id}/subjects`,{method:'PUT',body:JSON.stringify({academic_session_id:sessionId,subject_ids:existing&&!editing&&!chosenSubjects(name).length?(assignments[existing.id]??[]):chosenSubjects(name)})})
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

 if (pageLoading) return <TablePageSkeleton columns={(resource === 'classes' ? 5 : 3)+(canWrite(resource)?1:0)} variant={resource === 'classes' ? 'classes' : 'subjects'} />
 return <><PageHeader title={resource === 'classes' ? 'Classes & sections' : 'Subjects'} action={canWrite(resource) ? <Button onClick={() => show()}>Add {resource === 'classes' ? 'class' : 'subject'}</Button> : undefined} />{resource === 'classes' && <div className="mb-5 grid gap-3 sm:grid-cols-2"><StatCard label="Classes" value={new Set(rows.map((row) => row.class_id)).size} icon={School} tone={0} /><StatCard label="Sections" value={rows.filter((row) => row.section_id).length} icon={Layers} tone={1} /></div>}<DataTable key={resource} rows={rows} inlineFilters={resource === 'classes' ? ['class','section'] : []} filtersEnabled={resource !== 'subjects'} filters={resource === 'classes' ? [{key:'class',label:'Class',value:row=>row.name},{key:'section',label:'Section',value:row=>row.section||'-'}] : []} columns={resource === 'classes' ? [{key:'name',label:'Class / Section',render:row=><ClassBadge>{row.name} {row.section || '-'}</ClassBadge>},{key:'subject_count',label:'Subjects'},{key:'class_teacher',label:'Class teacher'},{key:'monitor',label:'Monitor'},{key:'student_count',label:'Students'}] : [{key:'name',label:'Subject name'},{key:'code',label:'Code',render:row=><Badge>{row.code}</Badge>},{key:'teacher_count',label:'Teachers'}]} onRowClick={setDetails} onEdit={canWrite(resource) ? show : undefined} onDelete={canWrite(resource) ? (row) => void remove(row).catch(() => undefined) : undefined} /><Modal size={resource === 'classes' ? 'xl' : 'lg'} open={!!details} title={details ? `${resource === 'classes' ? 'Class ' : ''}${details.name}${details.section ? `/${details.section}` : ''}` : ''} onClose={() => setDetails(null)}>{details && (resource === 'classes' ? <SetupDetails resource="classes" id={details.class_id ?? details.id} sectionId={details.section_id} /> : <SubjectDetails id={details.id}/>)}</Modal><Modal open={open} title={`${editing ? 'Edit' : 'Add'} ${resource === 'classes' ? 'class' : 'subject'}`} onClose={() => setOpen(false)} size="lg"><ConfirmForm confirm={!!editing} onSubmit={(e) => void save(e).catch(() => undefined)} className="space-y-4">{drafts.map((draft, index) => <div className="space-y-3 rounded-lg border p-3" key={index}>{!editing&&<div className="flex items-center justify-between gap-3"><p className="text-xs font-medium text-slate-500">{resource==='classes'?'Class':'Subject'} row {index+1}</p><Button type="button" size="sm" variant="ghost" disabled={busy||drafts.length===1} aria-label={`Remove ${resource==='classes'?'class':'subject'} row ${index+1}`} onClick={()=>setDrafts(values=>values.filter((_,i)=>i!==index))}><Trash2 size={13} className="mr-1"/>Remove row</Button></div>}<div className="grid grid-cols-1 gap-3 sm:grid-cols-2"><FieldLabel className="text-xs">{resource === 'classes' ? 'Class name' : 'Subject name'}<Input required value={draft.name} onChange={(e) => setDrafts(drafts.map((d, i) => i === index ? { ...d, name: e.target.value } : d))} /></FieldLabel><FieldLabel className="text-xs">{resource === 'classes' ? (editing ? 'Section (optional)' : 'Section') : 'Code'}<Input required={resource === 'subjects' || !editing} value={resource === 'classes' ? draft.section : draft.code} onChange={(e) => setDrafts(drafts.map((d, i) => i === index ? { ...d, [resource === 'classes' ? 'section' : 'code']: e.target.value } : d))} /></FieldLabel></div>{resource==='classes'&&!!subjectOptions.length&&<section><div className="mb-2 flex items-center justify-between gap-3"><h3 className="text-xs font-medium">Subjects for Class {draft.name||'-'}</h3><button type="button" className="text-xs text-[var(--color-primary)]" disabled={!sessionId} onClick={()=>setDrafts(values=>values.map((row,i)=>i===index||draft.name.trim()&&row.name.trim().toLowerCase()===draft.name.trim().toLowerCase()?{...row,subject_ids:draft.subject_ids.length===subjectOptions.length?[]:subjectOptions.map(subject=>subject.id)}:row))}>{draft.subject_ids.length===subjectOptions.length?'Clear all':'Select all'}</button></div>{sessionId?<div className="grid gap-2 sm:grid-cols-2">{subjectOptions.map(subject=><FieldLabel className="flex items-center gap-2 text-xs" key={subject.id}><input type="checkbox" checked={draft.subject_ids.includes(subject.id)} onChange={e=>setDrafts(values=>values.map((row,i)=>i===index||draft.name.trim()&&row.name.trim().toLowerCase()===draft.name.trim().toLowerCase()?{...row,subject_ids:e.target.checked?[...draft.subject_ids,subject.id]:draft.subject_ids.filter(id=>id!==subject.id)}:row))}/><Badge>{subject.code}</Badge>{subject.name}</FieldLabel>)}</div>:<p className="text-xs text-amber-700">Activate a session to assign subjects.</p>}<p className="mt-2 text-xs text-slate-500">Subjects apply to all sections of this class.</p></section>}</div>)}{!editing && <Button type="button" variant="secondary" disabled={busy} onClick={() => setDrafts([...drafts, { name: '', code: '', section: '', subject_ids:[] as string[] }])}>Add row</Button>}<div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancel</Button><Button disabled={busy}>{busy ? 'Saving...' : 'Save'}</Button></div></ConfirmForm></Modal></>
}
