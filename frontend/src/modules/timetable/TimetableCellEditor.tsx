import { useEffect, useState } from 'react'
import { api } from '../../core/apiClient'
import { showToast } from '../../core/Toast'
import { Button } from '../../components/ui/Button'
import { Modal } from '../../components/ui/Modal'
import { days, periodWindows, time, type Cell, type Lookup } from './types'

type Availability = { available: Array<{ id: string; name: string }>; unavailable: Array<{ id: string; name: string }>; applies_to_days: number[] }
export function TimetableCellEditor({ sessionId, cell, subjects, onSaved, onClose }: { sessionId: string; cell: Cell; subjects: Lookup[]; onSaved: () => void; onClose: () => void }) {
  const [subject, setSubject] = useState(cell.slot?.subject_id ?? ''), [teacher, setTeacher] = useState(cell.slot?.teacher_id ?? '')
  const [availability, setAvailability] = useState<Availability | null>(null), [loading, setLoading] = useState(false), [busy, setBusy] = useState(false), [confirm, setConfirm] = useState(false)
  const window = periodWindows(cell.plan)[cell.period_number - 1]
  const coordinate = { academic_session_id: sessionId, class_id: cell.class_id, section_id: cell.section_id, weekday: cell.weekday, period_number: cell.period_number }
  useEffect(() => {
    let cancelled = false
    setAvailability(null)
    if (!subject) { setLoading(false); return }
    setLoading(true)
    const query = new URLSearchParams({ academic_session_id: sessionId, class_id: cell.class_id, weekday: String(cell.weekday), period_number: String(cell.period_number), subject_id: subject })
    if (cell.section_id) query.set('section_id', cell.section_id)
    void api<Availability>(`/school/timetable/available-teachers?${query}`).then((data) => { if (!cancelled) { setAvailability(data); setTeacher((current) => data.available.some((item) => item.id === current) ? current : data.available[0]?.id ?? '') } }).catch(() => undefined).finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [sessionId, cell.class_id, cell.section_id, cell.weekday, cell.period_number, subject])
  async function save() {
    setBusy(true)
    try { await api('/school/timetable/cell', { method: 'PUT', body: JSON.stringify({ ...coordinate, subject_id: subject || null, teacher_id: subject ? teacher : null }) }); showToast('Timetable updated.', 'success'); onSaved(); onClose() }
    catch { /* Server checks conflicts again under the school lock. */ } finally { setBusy(false); setConfirm(false) }
  }
  return <><Modal open title={`${cell.label} · Period ${cell.period_number}`} onClose={() => { if (!busy) onClose() }}><p className="mb-4 text-xs text-slate-500">{days[cell.weekday]} · {time(window.start_minute)}–{time(window.end_minute)}{cell.plan.schedule_mode === 'DAILY' ? ' · Applies to every school day in this repeating timetable.' : ''}</p><form onSubmit={(event) => { event.preventDefault(); setConfirm(true) }}><fieldset disabled={busy} className="space-y-4"><label className="block text-xs text-slate-600">Subject<select className="mt-1 h-9 w-full rounded-lg border bg-white px-3 text-sm" value={subject} onChange={(event) => { setSubject(event.target.value); setTeacher('') }}><option value="">Free period</option>{subjects.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>{subject && <label className="block text-xs text-slate-600">Available teacher<select className="mt-1 h-9 w-full rounded-lg border bg-white px-3 text-sm" required disabled={loading || !availability?.available.length} value={teacher} onChange={(event) => setTeacher(event.target.value)}><option value="">{loading ? 'Checking availability...' : 'Select available teacher'}</option>{availability?.available.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select>{!loading && availability && <p className={`mt-2 text-xs ${availability.available.length ? 'text-slate-500' : 'text-rose-700'}`}>{availability.available.length ? `${availability.available.length} qualified teacher(s) free for this period.` : 'No qualified teacher is free. Choose another subject or free a conflicting period.'}{availability.unavailable.length ? ` Already scheduled: ${availability.unavailable.map((item) => item.name).join(', ')}.` : ''}</p>}</label>}<div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={onClose}>Cancel</Button><Button disabled={busy || loading || (!!subject && (!teacher || !availability?.available.some((item) => item.id === teacher)))}>Save period</Button></div></fieldset></form></Modal><Modal open={confirm} title="Update this timetable period?" size="sm" onClose={() => { if (!busy) setConfirm(false) }}><p className="text-sm text-slate-600">{cell.plan.schedule_mode === 'DAILY' ? 'This changes the period on every school day.' : 'This changes only the selected day and period.'} Teacher availability is verified again before saving.</p><div className="mt-4 flex justify-end gap-2"><Button variant="secondary" disabled={busy} onClick={() => setConfirm(false)}>Cancel</Button><Button disabled={busy} onClick={() => void save()}>{busy ? 'Saving...' : 'Confirm update'}</Button></div></Modal></>
}
