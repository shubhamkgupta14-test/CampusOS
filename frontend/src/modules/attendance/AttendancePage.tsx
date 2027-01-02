import { FieldLabel } from '../../components/ui/FieldLabel'
import { SearchField } from '../../components/ui/SearchField'
import { Dropdown } from '../../components/ui/Dropdown'
import { RegisterGridSkeleton } from '../../components/ui/PageSkeletons'
import { TeacherAttendancePage } from './TeacherAttendancePage'
import { Modal } from '../../components/ui/Modal'
import { usePermissions } from '../../core/permissions'
import { FilterPanel } from '../../components/ui/FilterPanel'
import { MonthRegister } from './MonthRegister'
import { useEffect, useMemo, useState } from 'react'
import { Check, Save } from 'lucide-react'
import { api } from '../../core/apiClient'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { PageHeader } from '../../components/ui/PageHeader'
import { Pagination } from '../../components/ui/Pagination'
import { usePagination } from '../../components/ui/usePagination'

type Lookup = { id: string; name: string; class_id?: string; is_active?: boolean; end_date?: string }
type Student = { id: string; full_name: string; academic_session_id: string; class_id: string; section_id: string | null; admission_no: string; roll_no: number }
type Status = 'PRESENT' | 'ABSENT' | 'LATE' | 'HALFDAY'

export function AttendancePage() {
  const [kind,setKind] = useState('students')
  return <><PageHeader title="Attendance" action={<FieldLabel className="flex items-center gap-3 text-xs text-slate-500">Attendance for<Dropdown aria-label="Attendance for" className="h-10 min-w-[180px] rounded-lg border bg-white px-3" value={kind} onChange={e=>setKind(e.target.value)}><option value="students">Students</option><option value="teachers">Teachers</option></Dropdown></FieldLabel>}/>{kind==='teachers'?<TeacherAttendancePage/>:<StudentAttendancePage/>}</>
}
function StudentAttendancePage() {
 const [savedStatuses,setSavedStatuses]=useState<Record<string,Status>>({})
 const [monthRecords,setMonthRecords]=useState<Record<string,Status>>({})
 const [pageLoading,setPageLoading]=useState(true)
  const { canWrite } = usePermissions()
  const [reason,setReason]=useState('')
  const [confirm,setConfirm] = useState(false)
  const [loadedScope, setLoadedScope] = useState('')
  const [search, setSearch] = useState(''); const [statusFilter, setStatusFilter] = useState(''); const [sortBy, setSortBy] = useState('name-asc')
  const [sessions, setSessions] = useState<Lookup[]>([]); const [classes, setClasses] = useState<Lookup[]>([]); const [sections, setSections] = useState<Lookup[]>([]); const [students, setStudents] = useState<Student[]>([])
  const [sessionId, setSessionId] = useState(''); const [classId, setClassId] = useState(() => new URLSearchParams(window.location.search).get('class') ?? ''); const [sectionId, setSectionId] = useState(() => new URLSearchParams(window.location.search).get('section') ?? ''); const [date, setDate] = useState(new Date().toLocaleDateString('en-CA')); const [statuses, setStatuses] = useState<Record<string, Status>>({}); const [busy, setBusy] = useState(false)
  useEffect(() => { void Promise.all([api<Lookup[]>('/school/setup/sessions'), api<Lookup[]>('/school/setup/classes'), api<Lookup[]>('/school/setup/sections'), api<Student[]>('/school/students')]).then(([s, c, sec, all]) => { setSessions(s); setSessionId(s.find((item) => item.is_active && (!item.end_date || item.end_date >= new Date().toLocaleDateString('en-CA')))?.id ?? ''); setClasses(c); setSections(sec); setStudents(all) }).catch(() => undefined).finally(()=>setPageLoading(false)) }, [])
  const visible = useMemo(() => students.filter((student) => student.academic_session_id === sessionId && student.class_id === classId && (student.section_id ?? '') === sectionId), [students, sessionId, classId, sectionId])
  const scope = JSON.stringify([sessionId, classId, sectionId, date])
  const rosterReady = loadedScope === scope
  useEffect(() => {
    let cancelled = false
    setStatuses({});setSavedStatuses({}); setLoadedScope('')
    if (!sessionId || !classId || !date) return
    const base = `/school/attendance?academic_session_id=${sessionId}&class_id=${classId}${sectionId ? `&section_id=${sectionId}` : ''}&attendance_date=`
    void api<Array<{ student_id: string; status: Status }>>(base + date).then((todayRows) => { if (!cancelled) { setStatuses(Object.fromEntries(todayRows.map((row) => [row.student_id, row.status])));setSavedStatuses(Object.fromEntries(todayRows.map((row) => [row.student_id, row.status]))); setLoadedScope(JSON.stringify([sessionId, classId, sectionId, date])) } }).catch(() => undefined)
    return () => { cancelled = true }
  }, [sessionId, classId, sectionId, date])
  const displayed = visible.filter((student) => `${student.full_name} ${student.admission_no} ${student.roll_no}`.toLowerCase().includes(search.trim().toLowerCase()) && (!statusFilter || (statuses[student.id] ?? 'PRESENT') === statusFilter)).sort((a,b)=>{if(sortBy.startsWith('day:')){const [,day,direction]=sortBy.split(':');const status=(id:string)=>day===date?statuses[id]??'':monthRecords[`${id}:${day}`]??'';return status(a.id).localeCompare(status(b.id))*(direction==='desc'?-1:1)}return a.full_name.localeCompare(b.full_name,undefined,{numeric:true})*(sortBy==='name-desc'?-1:1)})
  const pagination = usePagination(displayed, JSON.stringify([sessionId, classId, sectionId, date, search, statusFilter, sortBy]))
  function markAll(status: Status) { setStatuses(Object.fromEntries(visible.map((student) => [student.id, status]))) }
  const dirty=visible.some(student=>statuses[student.id]!==savedStatuses[student.id])
  const needsReason=visible.some(student=>savedStatuses[student.id] && (statuses[student.id]??'PRESENT')!==savedStatuses[student.id])
  async function save() { if (!rosterReady || busy || !dirty) return; setBusy(true); try { await api('/school/attendance', { method: 'POST', body: JSON.stringify({ reason:reason.trim()||null, academic_session_id: sessionId, class_id: classId, section_id: sectionId || null, attendance_date: date, entries: visible.map((student) => ({ student_id: student.id, status: statuses[student.id] ?? 'PRESENT' })) }) });setSavedStatuses(Object.fromEntries(visible.map(student=>[student.id,statuses[student.id]??'PRESENT'])));setStatuses(current=>({...Object.fromEntries(visible.map(student=>[student.id,'PRESENT' as Status])),...current})) } finally { setBusy(false) } }
  if(pageLoading) return <RegisterGridSkeleton variant="attendance" header={false}/>
  return <><section className="rounded-xl border border-slate-200 bg-white p-5"><div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-y border-slate-100 py-3"><div><p className="text-sm font-medium text-slate-700">{sessions.find((item) => item.id === sessionId)?.name ?? 'Select session'} / Class {classes.find((item) => item.id === classId)?.name ?? '-'} / {sections.find((item) => item.id === sectionId)?.name ?? '-'}</p><p className="mt-1 text-xs text-slate-500">{date} / {visible.length} students{classId && !rosterReady ? ' / Attendance is not loaded yet' : ''}</p></div>{canWrite('attendance') && <div className="flex gap-2"><Button size="sm" variant="secondary" disabled={!rosterReady || busy} onClick={() => markAll('PRESENT')}><Check size={14} className="mr-1" />Mark all present</Button><Button size="sm" onClick={() => {setReason('');setConfirm(true)}} disabled={!visible.length || busy || !rosterReady || !dirty}><Save size={14} className="mr-1" />{busy ? 'Saving...' : 'Save attendance'}</Button></div>}</div><div className="mt-4 flex flex-wrap items-end gap-3"><SearchField label="Search students" placeholder="Name, admission number or roll number" value={search} onChange={setSearch}/><Select label="Class" value={classId} onChange={value=>{setClassId(value);setSectionId('')}} options={classes.map(c=>[c.id,c.name])}/><Select label="Section" value={sectionId} onChange={setSectionId} options={sections.filter(s=>s.class_id===classId).map(s=>[s.id,s.name])}/><FieldLabel className="min-w-[180px] text-xs text-slate-500">Month<Input inputSize="lg" type="month" className="mt-1 h-10" value={date.slice(0,7)} onChange={e=>{const month=e.target.value;if(month){const today=new Date().toLocaleDateString('en-CA');setDate(month===today.slice(0,7)?today:`${month}-${new Date(Number(month.slice(0,4)),Number(month.slice(5)),0).getDate()}`)}}}/></FieldLabel><FilterPanel active={[sessionId,statusFilter].filter(Boolean).length} onClear={()=>{setStatusFilter('')}}><Select label="Session" value={sessionId} onChange={setSessionId} options={sessions.map(s=>[s.id,s.name])}/><Select label="Attendance status" value={statusFilter} onChange={setStatusFilter} options={['PRESENT','LATE','ABSENT','HALFDAY'].map(s=>[s,s])}/></FilterPanel><Button variant="ghost" onClick={() => { setSearch('');setStatusFilter('');setClassId('');setSectionId('');setSortBy('name-asc') }}>Clear</Button><span className="pb-2 text-xs text-slate-500">{displayed.length} of {visible.length}</span></div>{visible.length > 0 && !displayed.length && <p className="py-5 text-sm text-slate-500">No students match your search or filters.</p>}<MonthRegister onRecords={setMonthRecords} sortBy={sortBy} onSort={day=>setSortBy(s=>day?`day:${day}:${s===`day:${day}:asc`?'desc':'asc'}`:s==='name-desc'?'name-asc':'name-desc')} sessionId={sessionId} classId={classId} sectionId={sectionId} date={date} students={pagination.pageRows} statuses={statuses} editable={canWrite('attendance') && rosterReady && !busy} onChange={(id,status)=>setStatuses(current=>({...current,[id]:status}))} /><Pagination pagination={pagination} disabled={busy} /><Modal open={confirm} title="Confirm attendance update" size="sm" onClose={()=>setConfirm(false)}><p className="text-sm text-slate-600">Save attendance for {visible.length} students on {date}?</p>{needsReason&&<FieldLabel className="mt-4 block text-xs font-medium text-slate-600">Reason for correction *<textarea required minLength={3} maxLength={500} value={reason} onChange={e=>setReason(e.target.value)} className="mt-1 min-h-24 w-full rounded-lg border p-3"/></FieldLabel>}<div className="mt-5 flex justify-end gap-2"><Button variant="secondary" onClick={()=>setConfirm(false)}>Cancel</Button><Button disabled={busy||(needsReason&&reason.trim().length<3)} onClick={()=>void save().then(()=>setConfirm(false)).catch(()=>undefined)}>Confirm attendance</Button></div></Modal></section></>
}
function Select({ label, value, onChange, options }: { label: string; value: string; onChange: (value: string) => void; options: string[][] }) { return <FieldLabel className="min-w-[180px] text-xs font-medium text-slate-600">{label}<Dropdown value={value} onChange={(event) => onChange(event.target.value)} className="mt-1 h-10 w-full rounded-lg border px-3 text-sm"><option value="">{label.startsWith('Section') ? '-' : label === 'Attendance status' ? 'All' : 'Select'}</option>{options.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</Dropdown></FieldLabel> }


