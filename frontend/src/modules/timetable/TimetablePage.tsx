import { FieldLabel } from '../../components/ui/FieldLabel'
import { RegisterGridSkeleton } from '../../components/ui/PageSkeletons'
import { usePermissions } from '../../core/permissions'
import { StatCard } from '../../components/ui/StatCard'
import { Dropdown } from '../../components/ui/Dropdown'
import { useEffect, useState } from 'react'
import { CalendarDays, Plus, Printer, Users, School } from 'lucide-react'
import { api } from '../../core/apiClient'
import { useTheme } from '../../core/ThemeProvider'
import { PageHeader } from '../../components/ui/PageHeader'
import { Button } from '../../components/ui/Button'
import { PrintPreview } from '../../components/ui/PrintPreview'
import { SchoolTimetableGenerator } from './SchoolTimetableGenerator'
import { TimetableGrid } from './TimetableGrid'
import { TimetableCellEditor } from './TimetableCellEditor'
import { groupKey, schoolScopes, type Cell, type Lookup, type Plan, type Slot, type Teacher } from './types'

export function TimetablePage() {
  const [lookupLoading,setLookupLoading]=useState(true)
  const { canRead, canWrite } = usePermissions()
  const mayReadTeachers = canRead('teachers')
  const { school } = useTheme()
  const [sessions, setSessions] = useState<Lookup[]>([]), [classes, setClasses] = useState<Lookup[]>([]), [sections, setSections] = useState<Lookup[]>([]), [subjects, setSubjects] = useState<Lookup[]>([]), [teachers, setTeachers] = useState<Teacher[]>([])
  const [slots, setSlots] = useState<Slot[]>([]), [plans, setPlans] = useState<Plan[]>([]), [view, setView] = useState({class:'',section:''}), [loading, setLoading] = useState(true), [refresh, setRefresh] = useState(0)
  const [assignmentsLoading,setAssignmentsLoading]=useState(true)
  const [assignments,setAssignments]=useState<Record<string,string[]>>({})
  const [generating, setGenerating] = useState(false), [cell, setCell] = useState<Cell | null>(null), [printing, setPrinting] = useState(false)
  const session = sessions.find((item) => item.is_active && (item.end_date ?? '') >= new Date().toLocaleDateString('en-CA'))
  useEffect(() => {
    let cancelled = false
    void Promise.all([api<Lookup[]>('/school/setup/sessions'), api<Lookup[]>('/school/setup/classes'), api<Lookup[]>('/school/setup/sections'), api<Lookup[]>('/school/setup/subjects'), mayReadTeachers ? api<Teacher[]>('/school/teachers') : Promise.resolve([])])
      .then(([s, c, sec, sub, t]) => { if (!cancelled) { setSessions(s); setClasses(c); setSections(sec); setSubjects(sub); setTeachers(t) } }).catch(() => { if (!cancelled) setLoading(false) }).finally(()=>{if(!cancelled)setLookupLoading(false)})
    return () => { cancelled = true }
  }, [mayReadTeachers])
  useEffect(() => {
    let cancelled = false
    if (!session) { setSlots([]); setPlans([]); setLoading(false); return }
    setLoading(true)
    void Promise.all([api<Slot[]>(`/school/timetable?academic_session_id=${session.id}`), api<Plan[]>(`/school/timetable/plans?academic_session_id=${session.id}`)])
      .then(([data, saved]) => { if (!cancelled) { setSlots(data); setPlans(saved) } }).catch(() => undefined).finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [session?.id, refresh]) // eslint-disable-line react-hooks/exhaustive-deps
  const scopes = schoolScopes(classes, sections)
  const visible = scopes.filter((scope) => (!view.class || scope.class_id === view.class) && (!view.section || sections.find(section=>section.id===scope.section_id)?.name === view.section))
  useEffect(()=>{if(!session){setAssignmentsLoading(false);return}setAssignmentsLoading(true);void api<Array<{class_id:string;subject_ids:string[]}>>(`/school/setup/classes/subject-assignments?academic_session_id=${session.id}`).then(data=>setAssignments(Object.fromEntries(data.map(v=>[v.class_id,v.subject_ids])))).catch(()=>undefined).finally(()=>setAssignmentsLoading(false))},[session?.id]) // eslint-disable-line react-hooks/exhaustive-deps
  const reload = () => setRefresh((value) => value + 1)
  if(lookupLoading) return <RegisterGridSkeleton variant="timetable"/>
  return <><PageHeader title="Timetable" description={session ? `Current session · ${session.name} · Select a lesson cell to edit its subject or teacher.` : 'Set up an active academic session to create the school timetable.'} action={<div className="flex gap-2"><Button variant="secondary" disabled={!plans.length || loading} onClick={() => setPrinting(true)}><Printer size={15} className="mr-2" />Print timetable</Button>{canWrite('timetable') && <Button disabled={!session || !scopes.length || !subjects.length || loading || assignmentsLoading} onClick={() => setGenerating(true)}><Plus size={15} className="mr-2" />Generate school timetable</Button>}</div>} />
    <div className="mb-4 grid gap-3 sm:grid-cols-3">{[['Scheduled lessons', slots.length], ['Classes / sections', plans.length], ['Teachers scheduled', new Set(slots.map((slot) => slot.teacher_id)).size]].map(([label, value], index) => <StatCard key={label} label={String(label)} value={value} icon={[CalendarDays, School, Users][index]} tone={index} />)}</div>
    <div className="mb-4 flex flex-wrap items-end gap-3 rounded-xl border bg-white p-4">{(['class','section'] as const).map(key=><FieldLabel key={key} className="min-w-[180px] text-xs capitalize text-slate-500">{key}<Dropdown className="mt-1 h-10 rounded-lg border px-3" value={view[key]} onChange={e=>setView(d=>({...d,[key]:e.target.value,...(key==='class'?{section:''}:{})}))}><option value="">All</option>{(key==='class'?classes:[...new Map(sections.filter(sec=>!view.class||sec.class_id===view.class).map(sec=>[sec.name,{...sec,id:sec.name}])).values()]).map(item=><option key={item.id} value={item.id}>{item.name}</option>)}</Dropdown></FieldLabel>)}</div>
    {loading ? <RegisterGridSkeleton variant="timetable" header={false}/> : <div className="space-y-5">{visible.map((scope) => <TimetableGrid key={groupKey(scope)} scope={scope} plan={plans.find((plan) => groupKey(plan) === groupKey(scope))} slots={slots.filter((slot) => groupKey(slot) === groupKey(scope))} onEdit={canWrite('timetable') ? setCell : undefined} />)}{!scopes.length && <div className="flex items-center gap-3 rounded-xl border bg-white p-5 text-sm text-slate-500"><CalendarDays size={20} />Add classes and sections before generating a timetable.</div>}</div>}
    {generating && session && <SchoolTimetableGenerator sessionId={session.id} sessionName={session.name} scopes={scopes} assignments={assignments} subjects={subjects} teachers={teachers} replacing={!!plans.length || !!slots.length} onSaved={reload} onClose={() => setGenerating(false)} />}
    {cell && session && <TimetableCellEditor sessionId={session.id} cell={cell} subjects={subjects.filter(s=>assignments[cell.class_id]?.includes(s.id))} onSaved={reload} onClose={() => setCell(null)} />}
    {printing && <PrintPreview title="Print timetable" onClose={() => setPrinting(false)}><header className="mb-5 border-b pb-4 text-center"><h2 className="text-xl font-semibold">{school?.name ?? 'School timetable'}</h2><p className="mt-1 text-sm text-slate-500">Academic session {session?.name}</p></header><div className="space-y-6">{visible.filter((scope) => plans.some((plan) => groupKey(plan) === groupKey(scope))).map((scope) => <TimetableGrid key={groupKey(scope)} scope={scope} plan={plans.find((plan) => groupKey(plan) === groupKey(scope))} slots={slots.filter((slot) => groupKey(slot) === groupKey(scope))} />)}</div></PrintPreview>}
  </>
}
