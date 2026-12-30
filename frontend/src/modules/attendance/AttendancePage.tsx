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
  return <><div className="mb-4 flex items-center gap-3"><label className="text-xs text-slate-600">Attendance for<select aria-label="Attendance for" className="ml-3 h-9 rounded-lg border bg-white px-3 text-sm" value={kind} onChange={e=>setKind(e.target.value)}><option value="students">Students</option><option value="teachers">Teachers</option></select></label></div>{kind === 'teachers' ? <TeacherAttendancePage /> : <StudentAttendancePage />}</>
}
function StudentAttendancePage() {
 const [pageLoading,setPageLoading]=useState(true)
  const { canWrite } = usePermissions()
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
    setStatuses({}); setLoadedScope('')
    if (!sessionId || !classId || !date) return
    const base = `/school/attendance?academic_session_id=${sessionId}&class_id=${classId}${sectionId ? `&section_id=${sectionId}` : ''}&attendance_date=`
    void api<Array<{ student_id: string; status: Status }>>(base + date).then((todayRows) => { if (!cancelled) { setStatuses(Object.fromEntries(todayRows.map((row) => [row.student_id, row.status]))); setLoadedScope(JSON.stringify([sessionId, classId, sectionId, date])) } }).catch(() => undefined)
    return () => { cancelled = true }
  }, [sessionId, classId, sectionId, date])
  const displayed = visible.filter((student) => `${student.full_name} ${student.admission_no} ${student.roll_no}`.toLowerCase().includes(search.trim().toLowerCase()) && (!statusFilter || (statuses[student.id] ?? 'PRESENT') === statusFilter)).sort((a, b) => sortBy === 'roll' ? a.roll_no - b.roll_no : a.full_name.localeCompare(b.full_name, undefined, { numeric: true }) * (sortBy === 'name-desc' ? -1 : 1))
  const pagination = usePagination(displayed, JSON.stringify([sessionId, classId, sectionId, date, search, statusFilter, sortBy]))
  function markAll(status: Status) { setStatuses(Object.fromEntries(visible.map((student) => [student.id, status]))) }
  async function save() { if (!rosterReady || busy) return; setBusy(true); try { await api('/school/attendance', { method: 'POST', body: JSON.stringify({ academic_session_id: sessionId, class_id: classId, section_id: sectionId || null, attendance_date: date, entries: visible.map((student) => ({ student_id: student.id, status: statuses[student.id] ?? 'PRESENT' })) }) }) } finally { setBusy(false) } }
  if(pageLoading) return <RegisterGridSkeleton variant="attendance"/>
  return <><PageHeader title="Attendance" description="Mark daily attendance for a class and section." /><section className="rounded-xl border border-slate-200 bg-white p-5"><div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-y border-slate-100 py-3"><div><p className="text-sm font-medium text-slate-700">{sessions.find((item) => item.id === sessionId)?.name ?? 'Select session'} ? Class {classes.find((item) => item.id === classId)?.name ?? '-'} / {sections.find((item) => item.id === sectionId)?.name ?? '-'}</p><p className="mt-1 text-xs text-slate-500">{date} ? {visible.length} students{classId && !rosterReady ? ' ? Attendance is not loaded yet' : ''}</p></div>{canWrite('attendance') && <div className="flex gap-2"><Button size="sm" variant="secondary" disabled={!rosterReady || busy} onClick={() => markAll('PRESENT')}><Check size={14} className="mr-1" />Mark all present</Button><Button size="sm" onClick={() => setConfirm(true)} disabled={!visible.length || busy || !rosterReady}><Save size={14} className="mr-1" />{busy ? 'Saving...' : 'Save attendance'}</Button></div>}</div><div className="mt-4 flex flex-wrap items-end gap-3"><label className="min-w-[180px] flex-1 text-xs text-slate-500">Search students<Input className="mt-1" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Name, admission number or roll number" /></label><FilterPanel active={[sessionId, classId, sectionId, statusFilter].filter(Boolean).length} onClear={() => { setClassId(''); setSectionId(''); setStatusFilter(''); setSortBy('name-asc') }}><div className="grid gap-4 sm:grid-cols-1"><Select label="Active session" value={sessionId} onChange={setSessionId} options={sessions.map((item) => [item.id, item.name])} /><Select label="Class" value={classId} onChange={(value) => { setClassId(value); setSectionId('') }} options={classes.map((item) => [item.id, item.name])} /><Select label="Section (optional)" value={sectionId} onChange={setSectionId} options={sections.filter((item) => item.class_id === classId).map((item) => [item.id, item.name])} /><label className="text-xs font-medium text-slate-600">Date<input type="date" value={date} onChange={(event) => setDate(event.target.value)} className="mt-1 h-9 w-full rounded-lg border px-3 text-sm" /></label></div><Select label="Attendance status" value={statusFilter} onChange={setStatusFilter} options={['PRESENT', 'LATE', 'ABSENT', 'HALFDAY'].map((status) => [status, status === 'HALFDAY' ? 'Half-day' : status[0] + status.slice(1).toLowerCase()])} /><Select label="Sort" value={sortBy} onChange={setSortBy} options={[[ 'name-asc', 'Name A–Z' ], [ 'name-desc', 'Name Z–A' ], [ 'roll', 'Roll number' ]]} /></FilterPanel><Button variant="ghost" onClick={() => { setSearch(''); setStatusFilter(''); setSortBy('name-asc') }}>Clear</Button><span className="pb-2 text-xs text-slate-500">{displayed.length} of {visible.length}</span></div>{visible.length > 0 && !displayed.length && <p className="py-5 text-sm text-slate-500">No students match your search or filters.</p>}<MonthRegister sessionId={sessionId} classId={classId} sectionId={sectionId} date={date} students={pagination.pageRows} statuses={statuses} editable={canWrite('attendance') && rosterReady && !busy} onChange={(id,status)=>setStatuses(current=>({...current,[id]:status}))} /><Pagination pagination={pagination} disabled={busy} /><Modal open={confirm} title="Confirm attendance update" size="sm" onClose={()=>setConfirm(false)}><p className="text-sm text-slate-600">Save attendance for {visible.length} students on {date}?</p><div className="mt-5 flex justify-end gap-2"><Button variant="secondary" onClick={()=>setConfirm(false)}>Cancel</Button><Button disabled={busy} onClick={()=>void save().then(()=>setConfirm(false)).catch(()=>undefined)}>Confirm attendance</Button></div></Modal></section></>
}
function Select({ label, value, onChange, options }: { label: string; value: string; onChange: (value: string) => void; options: string[][] }) { return <label className="text-xs font-medium text-slate-600">{label}<select value={value} onChange={(event) => onChange(event.target.value)} className="mt-1 h-9 w-full rounded-lg border px-3 text-sm"><option value="">{label.startsWith('Section') ? '-' : label === 'Attendance status' ? 'All' : 'Select'}</option>{options.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select></label> }


