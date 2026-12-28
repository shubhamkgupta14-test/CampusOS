import { useEffect, useState } from 'react'
import { api } from '../../core/apiClient'
import { showToast } from '../../core/Toast'
import { DataTable } from '../../components/ui/DataTable'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Modal } from '../../components/ui/Modal'
import { ConfirmForm } from '../../components/ui/ConfirmForm'
import type { AcademicRecord, ResultRecord } from './studentProfile'

type Draft = { enrollment_id: string; subject_id: string; assessment_name: string; marks_obtained: string; maximum_marks: string; remarks: string }
export function StudentMarks({ studentId, records, onChanged }: { studentId: string; records: AcademicRecord[]; onChanged: () => void }) {
  const [subjects, setSubjects] = useState<Array<{ id: string; name: string }>>([])
  const [draft, setDraft] = useState<Draft | null>(null)
  const [editing, setEditing] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => { void api<Array<{ id: string; name: string }>>('/school/setup/subjects').then(setSubjects) }, [])
  function open(record: AcademicRecord, result?: ResultRecord) {
    setEditing(result?.id ?? null)
    setDraft({ enrollment_id: record.id, subject_id: result?.subject_id ?? '', assessment_name: result?.assessment_name ?? '', marks_obtained: result?.marks_obtained ?? '', maximum_marks: result?.maximum_marks ?? '100', remarks: result?.remarks ?? '' })
  }
  async function save() {
    if (!draft) return
    if (Number(draft.marks_obtained) > Number(draft.maximum_marks)) { showToast('Marks obtained cannot exceed maximum marks.'); return }
    setBusy(true)
    try { await api(`/school/students/${studentId}/results${editing ? `/${editing}` : ''}`, { method: editing ? 'PUT' : 'POST', body: JSON.stringify(draft) }); setDraft(null); onChanged(); showToast('Result saved.', 'success') }
    catch { /* API toast. */ } finally { setBusy(false) }
  }
  async function remove(result: ResultRecord) {
    try { await api(`/school/students/${studentId}/results/${result.id}`, { method: 'DELETE' }); onChanged(); showToast('Result deleted.', 'success') } catch { /* API toast. */ }
  }
  return <><div className="space-y-4">{records.map((record) => <section key={record.id} className="rounded-xl border bg-white p-4"><div className="mb-4 flex items-center justify-between gap-3"><div><h2 className="text-sm font-semibold">Session {record.session_name}</h2><p className="mt-1 text-xs text-slate-500">Class {record.class_name} / {record.section_name ?? '-'}</p></div><Button size="sm" onClick={() => open(record)}>Add result</Button></div><DataTable rows={record.results} searchable={false} filtersEnabled={false} columns={[{ key: 'subject_name', label: 'Subject' }, { key: 'assessment_name', label: 'Assessment' }, { key: 'marks_obtained', label: 'Marks obtained' }, { key: 'maximum_marks', label: 'Maximum marks' }, { key: 'remarks', label: 'Remarks' }]} onEdit={(result) => open(record, result)} onDelete={(result) => void remove(result)} empty="No subject results recorded for this session." /></section>)}{!records.length && <p className="rounded-xl border bg-white p-6 text-sm text-slate-500">No session enrollments available.</p>}</div><Modal open={!!draft} title={editing ? 'Edit subject result' : 'Add subject result'} onClose={() => { if (!busy) setDraft(null) }}>
    {draft && <ConfirmForm confirm={!!editing} onSubmit={(event) => { event.preventDefault(); void save() }} className="space-y-4"><label className="block text-xs text-slate-600">Subject<select required className="mt-1 h-9 w-full rounded-lg border bg-white px-3 text-sm" value={draft.subject_id} onChange={(event) => setDraft({ ...draft, subject_id: event.target.value })}><option value="">Select subject</option>{subjects.map((subject) => <option key={subject.id} value={subject.id}>{subject.name}</option>)}</select></label><label className="block text-xs text-slate-600">Assessment name<Input className="mt-1" required minLength={2} maxLength={80} placeholder="e.g. Annual examination" value={draft.assessment_name} onChange={(event) => setDraft({ ...draft, assessment_name: event.target.value })} /></label><div className="grid grid-cols-2 gap-3">{(['marks_obtained', 'maximum_marks'] as const).map((key) => <label className="text-xs text-slate-600" key={key}>{key === 'marks_obtained' ? 'Marks obtained' : 'Maximum marks'}<Input className="mt-1" type="number" required min={key === 'maximum_marks' ? '0.01' : '0'} max={key === 'marks_obtained' ? draft.maximum_marks : '99999.99'} step="0.01" value={draft[key]} onChange={(event) => setDraft({ ...draft, [key]: event.target.value })} /></label>)}</div><label className="block text-xs text-slate-600">Remarks<Input className="mt-1" maxLength={1000} value={draft.remarks} onChange={(event) => setDraft({ ...draft, remarks: event.target.value })} /></label><div className="flex justify-end gap-2"><Button type="button" variant="secondary" disabled={busy} onClick={() => setDraft(null)}>Cancel</Button><Button disabled={busy}>{busy ? 'Saving...' : 'Save result'}</Button></div></ConfirmForm>}
  </Modal></>
}
