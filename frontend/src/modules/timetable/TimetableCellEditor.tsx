import { FieldLabel } from '../../components/ui/FieldLabel'
import { Dropdown } from '../../components/ui/Dropdown'
import { TablePageSkeleton } from '../../components/ui/PageSkeletons'
import { useEffect, useState } from 'react'
import { ArrowLeftRight, Check, UserCheck } from 'lucide-react'
import { api } from '../../core/apiClient'
import { showToast } from '../../core/Toast'
import { Button } from '../../components/ui/Button'
import { Modal } from '../../components/ui/Modal'
import { Badge } from '../../components/ui/Badge'
import { days, periodWindows, time, type Cell, type Lookup } from './types'

type Assignment = { id: string; class_name: string; section_name: string | null; subject_name: string; weekday: number; start_minute: number; end_minute: number }
type TeacherOption = { id: string; name: string; status: 'CURRENT' | 'AVAILABLE' | 'BUSY' | 'INELIGIBLE'; can_assign: boolean; can_swap: boolean; reason: string; assignments: Assignment[] }
type Options = { teachers: TeacherOption[]; current_teacher_id: string | null; current_slot_id: string | null; applies_to_days: number[] }
type Action = { kind: 'ASSIGN' | 'SWAP'; teacher: TeacherOption } | { kind: 'CLEAR' }

export function TimetableCellEditor({ sessionId, cell, subjects, onSaved, onClose }: { sessionId: string; cell: Cell; subjects: Lookup[]; onSaved: () => void; onClose: () => void }) {
  const [subject, setSubject] = useState(cell.slot?.subject_id ?? ''), [options, setOptions] = useState<Options | null>(null), [loading, setLoading] = useState(!!cell.slot?.subject_id), [busy, setBusy] = useState(false), [action, setAction] = useState<Action | null>(null)
  const window = periodWindows(cell.plan)[cell.period_number - 1]
  const coordinate = { academic_session_id: sessionId, class_id: cell.class_id, section_id: cell.section_id, weekday: cell.weekday, period_number: cell.period_number }
  useEffect(() => {
    let cancelled = false
    setOptions(null)
    if (!subject) { setLoading(false); return }
    setLoading(true)
    const query = new URLSearchParams({ academic_session_id: sessionId, class_id: cell.class_id, weekday: String(cell.weekday), period_number: String(cell.period_number), subject_id: subject })
    if (cell.section_id) query.set('section_id', cell.section_id)
    void api<Options>(`/school/timetable/available-teachers?${query}`).then((data) => { if (!cancelled) setOptions(data) }).catch(() => undefined).finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [sessionId, cell.class_id, cell.section_id, cell.weekday, cell.period_number, subject])
  async function save() {
    if (!action) return
    setBusy(true)
    try {
      if (action.kind === 'SWAP') {
        const target = action.teacher.assignments.find((item) => item.weekday === cell.weekday) ?? action.teacher.assignments[0]
        if (!options?.current_teacher_id || !options.current_slot_id || !target) return
        await api('/school/timetable/cell/swap', { method: 'PUT', body: JSON.stringify({ ...coordinate, subject_id: subject, teacher_id: action.teacher.id, expected_teacher_id: options.current_teacher_id, source_slot_id: options.current_slot_id, target_slot_id: target.id }) })
      } else await api('/school/timetable/cell', { method: 'PUT', body: JSON.stringify({ ...coordinate, subject_id: action.kind === 'CLEAR' ? null : subject, teacher_id: action.kind === 'CLEAR' ? null : action.teacher.id }) })
      showToast(action.kind === 'SWAP' ? 'Teachers swapped between the lessons.' : 'Timetable updated.', 'success'); onSaved(); onClose()
    } catch { /* Both assignments and swaps are rechecked under the school lock. */ } finally { setBusy(false); setAction(null) }
  }
  return <><Modal open title={`${cell.label} · Period ${cell.period_number}`} size="xl" onClose={() => { if (!busy) onClose() }}><p className="mb-4 text-xs text-slate-500">{days[cell.weekday]} · {time(window.start_minute)}–{time(window.end_minute)}{cell.plan.schedule_mode === 'DAILY' ? ' · Changes apply to every school day in this repeating timetable.' : ''}</p>{cell.slot&&<section className="mb-4 rounded-lg border bg-slate-50 p-3"><h3 className="text-xs font-medium text-slate-500">Current assignment</h3><div className="mt-2 grid gap-3 sm:grid-cols-2"><div><p className="text-xs text-slate-500">Teacher</p><p className="mt-1 text-sm font-medium">{cell.slot.teacher_name}</p></div><div><p className="text-xs text-slate-500">Subject</p><p className="mt-1 text-sm">{cell.slot.subject_name}</p></div></div></section>}{cell.period_number===1&&<p className="mb-3 rounded-lg bg-amber-50 p-3 text-xs text-amber-800">The first period is reserved for the assigned class teacher. Choose a subject they are qualified to teach.</p>}<FieldLabel className="block text-xs text-slate-600">Subject<Dropdown disabled={busy} className="mt-1 h-9 w-full rounded-lg border bg-white px-3 text-sm" value={subject} onChange={(event) => setSubject(event.target.value)}><option value="">Free period</option>{subjects.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</Dropdown></FieldLabel>
    {subject ? loading ? <div className="mt-4"><TablePageSkeleton variant="teacher-options" header={false} columns={4} rows={3}/></div> : options ? <div className="mt-4 overflow-x-auto rounded-lg border"><table className="w-full text-left text-xs"><thead className="bg-slate-50 text-slate-500"><tr><th className="px-3 py-3 font-medium">Teacher</th><th className="px-3 py-3 font-medium">Status</th><th className="px-3 py-3 font-medium">Assigned lesson at this time</th><th className="px-3 py-3 font-medium">Action</th></tr></thead><tbody>{options.teachers.map((teacher) => <tr key={teacher.id} className={`border-t ${teacher.status === 'CURRENT' ? 'bg-slate-50' : ''}`}><td className="px-3 py-3 font-medium text-slate-800">{teacher.name}</td><td className="px-3 py-3"><Badge tone={teacher.status === 'AVAILABLE' ? 'success' : 'neutral'}>{teacher.status === 'CURRENT' ? 'Assigned' : teacher.status === 'AVAILABLE' ? 'Available' : teacher.status === 'BUSY' ? 'Assigned elsewhere' : 'Not eligible'}</Badge></td><td className="px-3 py-3 text-slate-600">{teacher.assignments.length ? [...new Map(teacher.assignments.map((item) => [`${item.class_name}:${item.section_name}:${item.subject_name}:${item.start_minute}`, item])).values()].map((item) => <p key={item.id}>{item.class_name} / {item.section_name ?? '-'} · {item.subject_name}<span className="mt-1 block text-[10px] text-slate-400">{time(item.start_minute)}–{time(item.end_minute)}</span></p>) : '-'}{teacher.reason && <p className="mt-1 max-w-56 text-[10px] text-slate-400">{teacher.reason}</p>}</td><td className="px-3 py-3">{teacher.status === 'CURRENT' ? <Button type="button" size="sm" variant="ghost" aria-label={`Keep ${teacher.name}`} disabled={busy || !teacher.can_assign} onClick={() => setAction({ kind: 'ASSIGN', teacher })}><Check size={13} className="mr-1" />Keep</Button> : teacher.status === 'AVAILABLE' ? <Button type="button" size="sm" variant="ghost" aria-label={`Assign ${teacher.name}`} disabled={busy || !teacher.can_assign} onClick={() => setAction({ kind: 'ASSIGN', teacher })}><UserCheck size={14} className="mr-1" />Assign</Button> : teacher.status === 'BUSY' ? <Button type="button" size="sm" variant="ghost" aria-label={`Swap with ${teacher.name}`} title={teacher.reason || 'Exchange the teachers in both lessons'} disabled={busy || !teacher.can_swap} onClick={() => setAction({ kind: 'SWAP', teacher })}><ArrowLeftRight size={14} className="mr-1" />Swap</Button> : <span className="text-slate-300">-</span>}</td></tr>)}</tbody></table>{!options.teachers.length&&<p className="p-4 text-xs text-slate-500">No eligible teacher is available for this subject and class/section. Check the class teacher and teaching assignments.</p>}</div> : <p className="py-5 text-sm text-slate-500">Teacher options could not be loaded. Reopen the cell to try again.</p> : <p className="mt-4 text-xs text-slate-500">Clear the assignment to keep this period free.</p>}
    <div className="mt-5 flex justify-end gap-2"><Button type="button" variant="secondary" disabled={busy} onClick={onClose}>Close</Button><Button type="button" variant="ghost" disabled={busy} onClick={() => setAction({ kind: 'CLEAR' })}>Clear period</Button></div></Modal><Modal open={!!action} title={action?.kind === 'SWAP' ? 'Swap these teachers?' : 'Update this timetable period?'} size="sm" onClose={() => { if (!busy) setAction(null) }}><p className="text-sm text-slate-600">{action?.kind === 'SWAP' ? 'Both teachers will exchange lessons. This period uses the selected subject; the other lesson keeps its subject. Class and subject eligibility are checked on both sides.' : 'The selected assignment will be updated.'} {cell.plan.schedule_mode === 'DAILY' ? 'This affects every school day.' : 'This affects the selected day.'}</p><div className="mt-4 flex justify-end gap-2"><Button variant="secondary" disabled={busy} onClick={() => setAction(null)}>Cancel</Button><Button disabled={busy} onClick={() => void save()}>{busy ? 'Saving...' : 'Confirm update'}</Button></div></Modal></>
}
