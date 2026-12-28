import { useEffect, useState } from 'react'
import { CalendarDays, Plus, Trash2 } from 'lucide-react'
import { api } from '../../core/apiClient'
import { showToast } from '../../core/Toast'
import { PageHeader } from '../../components/ui/PageHeader'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { DataTable } from '../../components/ui/DataTable'
import { Modal } from '../../components/ui/Modal'
import { ConfirmForm } from '../../components/ui/ConfirmForm'

type Lookup = { id: string; name: string; class_id?: string; is_active?: boolean; end_date?: string }
type Teacher = { id: string; full_name: string; subject_ids: string[] }
type Slot = Record<string, unknown> & { id: string; class_id: string; section_id: string | null; class_name: string; section_name: string | null; subject_name: string; teacher_name: string; teacher_id: string; weekday: number; period_number: number; start_minute: number; end_minute: number }
type Load = { key: string; class_id: string; section_id: string; subject_id: string; teacher_id: string; periods_per_week: string }
type Plan = { class_id: string; section_id: string | null; weekdays: number[]; periods_per_day: number; start_minute: number; period_duration: number }
const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
const time = (minutes: number) => `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`
const groupKey = (item: { class_id: string; section_id: string | null }) => `${item.class_id}:${item.section_id ?? ''}`
const blankLoad = (): Load => ({ key: crypto.randomUUID(), class_id: '', section_id: '', subject_id: '', teacher_id: '', periods_per_week: '5' })

export function TimetablePage() {
  const [sessions, setSessions] = useState<Lookup[]>([]), [classes, setClasses] = useState<Lookup[]>([]), [sections, setSections] = useState<Lookup[]>([]), [subjects, setSubjects] = useState<Lookup[]>([]), [teachers, setTeachers] = useState<Teacher[]>([])
  const [rows, setRows] = useState<Slot[]>([]), [group, setGroup] = useState(''), [loading, setLoading] = useState(true), [refresh, setRefresh] = useState(0)
  const [plans, setPlans] = useState<Plan[]>([])
  const [open, setOpen] = useState(false), [busy, setBusy] = useState(false), [details, setDetails] = useState<Slot | null>(null)
  const [loads, setLoads] = useState<Load[]>([blankLoad()]), [weekdays, setWeekdays] = useState([0, 1, 2, 3, 4]), [periods, setPeriods] = useState('8'), [start, setStart] = useState('08:30'), [duration, setDuration] = useState('40'), [replace, setReplace] = useState(false)
  const session = sessions.find((item) => item.is_active && (item.end_date ?? '') >= new Date().toLocaleDateString('en-CA'))
  useEffect(() => {
    void Promise.all([api<Lookup[]>('/school/setup/sessions'), api<Lookup[]>('/school/setup/classes'), api<Lookup[]>('/school/setup/sections'), api<Lookup[]>('/school/setup/subjects'), api<Teacher[]>('/school/teachers')])
      .then(([s, c, sec, sub, t]) => { setSessions(s); setClasses(c); setSections(sec); setSubjects(sub); setTeachers(t) }).catch(() => setLoading(false))
  }, [])
  useEffect(() => {
    let cancelled = false
    setRows([]); setPlans([])
    if (!session) { setLoading(false); return }
    setLoading(true)
    void Promise.all([api<Slot[]>(`/school/timetable?academic_session_id=${session.id}`), api<Plan[]>(`/school/timetable/plans?academic_session_id=${session.id}`)]).then(([data, savedPlans]) => {
      if (!cancelled) { setRows(data); setPlans(savedPlans); setGroup((current) => current || (savedPlans[0] ? groupKey(savedPlans[0]) : data[0] ? groupKey(data[0]) : '')) }
    }).catch(() => undefined).finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [session?.id, refresh]) // eslint-disable-line react-hooks/exhaustive-deps
  const visible = rows.filter((row) => !group || groupKey(row) === group)
  const chosenGroups = new Set(loads.map((load) => groupKey(load)))
  const replacing = rows.some((row) => chosenGroups.has(groupKey(row))) || plans.some((plan) => chosenGroups.has(groupKey(plan)))
  function updateLoad(key: string, field: keyof Omit<Load, 'key'>, value: string) {
    setLoads((current) => current.map((load) => load.key === key ? { ...load, [field]: value, ...(field === 'class_id' ? { section_id: '' } : {}), ...(field === 'subject_id' ? { teacher_id: '' } : {}) } : load))
  }
  async function generate() {
    if (!session) return
    if (!weekdays.length) { showToast('Select at least one school day.'); return }
    setBusy(true)
    try {
      const result = await api<{ periods_created: number }>('/school/timetable/generate', { method: 'POST', body: JSON.stringify({ academic_session_id: session.id, weekdays, periods_per_day: Number(periods), start_time: start, period_duration: Number(duration), replace_existing: replace, requirements: loads.map(({ class_id, section_id, subject_id, teacher_id, periods_per_week }) => ({ class_id, section_id: section_id || null, subject_id, teacher_id, periods_per_week: Number(periods_per_week) })) }) })
      showToast(`${result.periods_created} conflict-free periods scheduled.`, 'success'); setOpen(false); setGroup(groupKey(loads[0])); setRefresh((value) => value + 1)
    } catch { /* Shared API toast. Existing schedules remain intact on failure. */ } finally { setBusy(false) }
  }
  async function remove(row: Slot) { try { await api(`/school/timetable/${row.id}`, { method: 'DELETE' }); setDetails(null); setRefresh((value) => value + 1); showToast('Timetable period deleted.', 'success') } catch { /* API toast. */ } }
  function select(label: string, value: string, options: Array<{ id: string; name: string }>, onChange: (value: string) => void, optional = false) {
    return <label className="text-xs font-medium text-slate-600">{label}<select className="mt-1 h-9 w-full rounded-lg border bg-white px-2 text-sm" required={!optional} value={value} onChange={(event) => onChange(event.target.value)}><option value="">{optional ? 'Whole class (no section)' : 'Select'}</option>{options.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
  }
  return <><PageHeader title="Timetable" description={session ? `Current session · ${session.name}` : 'Set up an active academic session to create the school timetable.'} action={<Button disabled={!session || loading} onClick={() => { setLoads([blankLoad()]); setReplace(false); setOpen(true) }}><Plus size={15} className="mr-2" />Add timetable</Button>} />
    <div className="mb-4 grid gap-3 sm:grid-cols-3">{[['Scheduled periods', rows.length], ['Classes / sections', new Set(rows.map(groupKey)).size], ['Teachers scheduled', new Set(rows.map((row) => row.teacher_id)).size]].map(([label, value]) => <div key={label} className="rounded-xl border bg-white p-4"><p className="text-xs text-slate-500">{label}</p><p className="mt-2 text-xl font-semibold">{value}</p></div>)}</div>
    <label className="mb-4 block max-w-xs text-xs font-medium text-slate-600">View class / section<select className="mt-1 h-9 w-full rounded-lg border bg-white px-3 text-sm" value={group} onChange={(event) => setGroup(event.target.value)}><option value="">All classes (period list)</option>{classes.flatMap((schoolClass) => [{ id: `${schoolClass.id}:`, name: `Class ${schoolClass.name} / -` }, ...sections.filter((section) => section.class_id === schoolClass.id).map((section) => ({ id: `${schoolClass.id}:${section.id}`, name: `Class ${schoolClass.name} / ${section.name}` }))]).map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
    {loading ? <p className="p-6 text-sm text-slate-500">Loading current timetable...</p> : <>{group && <WeeklyGrid rows={visible} plan={plans.find((plan) => groupKey(plan) === group)} />}<DataTable paginationKey={`${session?.id}:${group}`} rows={visible} onRowClick={setDetails} onDelete={(row) => void remove(row)} columns={[{ key: 'class_name', label: 'Class / Section', render: (row) => `${row.class_name} / ${row.section_name ?? '-'}` }, { key: 'weekday', label: 'Day', filter: true, render: (row) => days[row.weekday] }, { key: 'period_number', label: 'Period' }, { key: 'start_minute', label: 'Time', render: (row) => `${time(row.start_minute)}–${time(row.end_minute)}` }, { key: 'subject_name', label: 'Subject', filter: true }, { key: 'teacher_name', label: 'Teacher', filter: true }]} empty={session ? 'No timetable scheduled for this selection.' : 'No active academic session.'} /></>}
    <Modal open={open} title="Generate timetable" size="lg" onClose={() => { if (!busy) setOpen(false) }}><p className="mb-4 text-xs text-slate-500">Session {session?.name}. Enter each subject’s weekly teaching load. Unused periods remain free. Teachers must be assigned to the selected subject.</p><ConfirmForm confirm={replacing} onSubmit={(event) => { event.preventDefault(); void generate() }}><fieldset disabled={busy} className="space-y-5"><section className="rounded-lg border p-4"><h2 className="mb-3 text-sm font-medium">School day</h2><div className="grid gap-3 sm:grid-cols-3">{([['Periods per day', periods, setPeriods, 'number'], ['Start time', start, setStart, 'time'], ['Period duration (minutes)', duration, setDuration, 'number']] as const).map(([label, value, set, type]) => <label key={label} className="text-xs text-slate-600">{label}<Input className="mt-1" required type={type} min={type === 'number' ? label === 'Periods per day' ? 1 : 5 : undefined} max={type === 'number' ? label === 'Periods per day' ? 12 : 120 : undefined} value={value} onChange={(event) => set(event.target.value)} /></label>)}</div><div className="mt-4 flex flex-wrap gap-3">{days.map((day, index) => <label className="flex items-center gap-1.5 text-xs text-slate-600" key={day}><input type="checkbox" checked={weekdays.includes(index)} onChange={(event) => setWeekdays((current) => event.target.checked ? [...current, index].sort() : current.filter((value) => value !== index))} />{day.slice(0, 3)}</label>)}</div></section>
      <section><h2 className="mb-3 text-sm font-medium">Subject teaching loads</h2><div className="space-y-3">{loads.map((load, index) => <div key={load.key} className="rounded-lg border p-3"><div className="mb-3 flex items-center justify-between"><span className="text-xs font-medium text-slate-500">Subject {index + 1}</span><button type="button" aria-label={`Remove subject ${index + 1}`} disabled={loads.length === 1} className="rounded p-1 text-rose-600 disabled:opacity-30" onClick={() => setLoads((current) => current.filter((item) => item.key !== load.key))}><Trash2 size={14} /></button></div><div className="grid gap-3 sm:grid-cols-2">{select('Class', load.class_id, classes, (value) => updateLoad(load.key, 'class_id', value))}{select('Section', load.section_id, sections.filter((item) => item.class_id === load.class_id), (value) => updateLoad(load.key, 'section_id', value), true)}{select('Subject', load.subject_id, subjects, (value) => updateLoad(load.key, 'subject_id', value))}{select('Teacher', load.teacher_id, teachers.filter((teacher) => teacher.subject_ids.includes(load.subject_id)).map((teacher) => ({ id: teacher.id, name: teacher.full_name })), (value) => updateLoad(load.key, 'teacher_id', value))}<label className="text-xs font-medium text-slate-600">Periods per week<Input className="mt-1" type="number" required min={1} max={weekdays.length * Number(periods)} value={load.periods_per_week} onChange={(event) => updateLoad(load.key, 'periods_per_week', event.target.value)} /></label></div></div>)}</div><Button type="button" variant="secondary" size="sm" className="mt-3" disabled={loads.length >= 60} onClick={() => { const last = loads[loads.length - 1]; setLoads([...loads, { ...blankLoad(), class_id: last.class_id, section_id: last.section_id }]) }}><Plus size={14} className="mr-1" />Add row</Button></section>
      {replacing && <label className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800"><input type="checkbox" required checked={replace} onChange={(event) => setReplace(event.target.checked)} />Replace the complete existing timetable for the selected classes/sections. Other schedules remain unchanged.</label>}
      <div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setOpen(false)}>Cancel</Button><Button disabled={busy}>{busy ? 'Generating...' : 'Generate timetable'}</Button></div></fieldset></ConfirmForm></Modal>
    <Modal open={!!details} title="Scheduled period" onClose={() => setDetails(null)}>{details && <dl className="grid grid-cols-2 gap-4">{[['Class / Section', `${details.class_name} / ${details.section_name ?? '-'}`], ['Day', days[details.weekday]], ['Period', details.period_number], ['Time', `${time(details.start_minute)}–${time(details.end_minute)}`], ['Subject', details.subject_name], ['Teacher', details.teacher_name]].map(([label, value]) => <div key={label}><dt className="text-xs text-slate-500">{label}</dt><dd className="mt-1 text-sm">{value}</dd></div>)}</dl>}</Modal>
  </>
}

function WeeklyGrid({ rows, plan }: { rows: Slot[]; plan?: Plan }) {
  if (!rows.length && !plan) return <div className="mb-5 flex items-center gap-3 rounded-xl border bg-white p-5 text-sm text-slate-500"><CalendarDays size={20} />No timetable available for this class / section.</div>
  const weekdays = plan?.weekdays ?? [...new Set(rows.map((row) => row.weekday))].sort()
  const times = plan ? Array.from({ length: plan.periods_per_day }, (_, index) => ({ period_number: index + 1, start_minute: plan.start_minute + index * plan.period_duration, end_minute: plan.start_minute + (index + 1) * plan.period_duration })) : [...new Map(rows.map((row) => [`${row.start_minute}:${row.end_minute}`, row])).values()].sort((a, b) => a.start_minute - b.start_minute)
  return <section className="mb-5 overflow-x-auto rounded-xl border bg-white"><table className="w-full min-w-[600px] border-collapse text-left text-xs"><caption className="border-b px-4 py-3 text-left text-sm font-semibold">Weekly timetable</caption><thead className="bg-slate-50"><tr><th className="border-b px-4 py-3 font-medium text-slate-500">Period / Time</th>{weekdays.map((day) => <th key={day} className="border-b px-3 py-3 font-medium text-slate-500">{days[day]}</th>)}</tr></thead><tbody>{times.map((period) => <tr key={`${period.start_minute}:${period.end_minute}`}><th className="border-b bg-slate-50 px-4 py-3 font-medium text-slate-600">Period {period.period_number}<span className="mt-1 block whitespace-nowrap text-[11px] font-normal text-slate-400">{time(period.start_minute)}–{time(period.end_minute)}</span></th>{weekdays.map((day) => { const slot = rows.find((row) => row.weekday === day && row.start_minute === period.start_minute && row.end_minute === period.end_minute); return <td key={day} className="border-b border-l px-3 py-3">{slot ? <><p className="font-medium text-[var(--color-primary)]">{slot.subject_name}</p><p className="mt-1 text-[11px] text-slate-500">{slot.teacher_name}</p></> : <span className="text-slate-300">Free</span>}</td> })}</tr>)}</tbody></table></section>
}
