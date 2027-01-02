import { FieldLabel } from '../../components/ui/FieldLabel'
import { usePermissions } from '../../core/permissions'
import { useState } from 'react'
import { ChevronDown, Pencil } from 'lucide-react'
import { api } from '../../core/apiClient'
import { showToast } from '../../core/Toast'
import { Badge, StatusBadge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { Modal } from '../../components/ui/Modal'
import { ConfirmForm } from '../../components/ui/ConfirmForm'
import { DetailValue } from './StudentInfo'
import { placementLabel, statusLabel, type AcademicRecord } from './studentProfile'

export function StudentAcademic({ studentId, records, onChanged }: { studentId: string; records: AcademicRecord[]; onChanged: () => void }) {
  const { canWrite } = usePermissions()
  const [editing, setEditing] = useState<AcademicRecord | null>(null)
  const [remarks, setRemarks] = useState('')
  const [busy, setBusy] = useState(false)
  async function save() {
    if (!editing) return
    setBusy(true)
    try { await api(`/school/students/${studentId}/enrollments/${editing.id}/remarks`, { method: 'PATCH', body: JSON.stringify({ remarks }) }); setEditing(null); onChanged(); showToast('Session remarks updated.', 'success') }
    catch { /* API errors use the shared toast. */ } finally { setBusy(false) }
  }
  return <><div className="space-y-3">{records.length ? records.map((record) => <details key={record.id} open={record.is_active} className="group rounded-xl border bg-white"><summary className="flex cursor-pointer list-none items-center justify-between gap-3 p-4"><div><span className="text-sm font-semibold">Session {record.session_name}</span><span className="ml-3 text-xs text-slate-500">Class {placementLabel(record)}</span></div><div className="flex items-center gap-3"><Badge tone={record.status === 'ACTIVE' ? 'success' : 'neutral'}>{statusLabel(record.status)}</Badge><ChevronDown size={16} className="text-slate-400 transition group-open:rotate-180" /></div></summary><div className="border-t p-4"><dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3"><DetailValue label="Class / Section" value={placementLabel(record)} /><DetailValue label="Roll number" value={record.roll_no} /><div><dt className="text-xs text-slate-500">Enrollment status</dt><dd className="mt-1"><StatusBadge>{statusLabel(record.status)}</StatusBadge></dd></div><DetailValue label="Recorded marks" value={record.marks_obtained === null ? 'No results recorded' : `${record.marks_obtained} / ${record.maximum_marks}`} /><DetailValue label="Overall percentage" value={record.percentage === null ? 'No results recorded' : `${record.percentage}%`} /><DetailValue label="Session period" value={`${record.start_date} to ${record.end_date}`} /></dl><div className="mt-4 flex items-start justify-between gap-3 border-t pt-4"><DetailValue label="Academic remarks" value={record.remarks || 'No remarks recorded'} />{canWrite('student_academics') && <Button size="sm" variant="ghost" onClick={() => { setEditing(record); setRemarks(record.remarks) }}><Pencil size={13} className="mr-1.5" />Edit remarks</Button>}</div></div></details>) : <p className="rounded-xl border bg-white p-6 text-sm text-slate-500">No academic sessions recorded.</p>}</div><Modal open={!!editing} title={`Session ${editing?.session_name ?? ''} · Academic remarks`} onClose={() => { if (!busy) setEditing(null) }}><ConfirmForm confirm onSubmit={(event) => { event.preventDefault(); void save() }}><FieldLabel className="text-xs text-slate-600">Remarks<textarea className="mt-1 min-h-28 w-full rounded-lg border p-3 text-sm" maxLength={1000} value={remarks} onChange={(event) => setRemarks(event.target.value)} /></FieldLabel><div className="mt-5 flex justify-end gap-2"><Button type="button" variant="secondary" disabled={busy} onClick={() => setEditing(null)}>Cancel</Button><Button disabled={busy}>Save remarks</Button></div></ConfirmForm></Modal></>
}
