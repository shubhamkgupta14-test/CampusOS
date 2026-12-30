import { Dropdown } from '../../components/ui/Dropdown'
import { TablePageSkeleton, DrawerSkeleton } from '../../components/ui/PageSkeletons'
import { usePermissions } from '../../core/permissions'
import { useEffect, useRef, useState } from 'react'
import { CreditCard, FileBadge, GraduationCap } from 'lucide-react'
import { api } from '../../core/apiClient'
import { showToast } from '../../core/Toast'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Modal } from '../../components/ui/Modal'
import { DataTable } from '../../components/ui/DataTable'
import { PrintPreview } from '../../components/ui/PrintPreview'
import { assessmentGroups, type StudentProfile } from './studentProfile'

type Kind = 'ID_CARD' | 'REPORT_CARD' | 'BONAFIDE'
type DocumentRow = Record<string, unknown> & { id: string; kind: Kind; document_no: string; created_at: string; session_name: string; assessment_name: string | null }
type Document = DocumentRow & { school_name: string; school_code: string; student_name: string; admission_no: string; dob: string | null; guardian_name: string; guardian_phone: string; class_name: string; section_name: string | null; roll_no: number; issued_on: string; issued_by: string; purpose: string; remarks: string; results: Array<{ subject_name: string; marks_obtained: string; maximum_marks: string; remarks: string }>; total_obtained: string | null; total_maximum: string | null; percentage: string | null }
const kinds = [{ key: 'ID_CARD' as const, label: 'Student ID card', description: 'School identification with session and class details.', Icon: CreditCard }, { key: 'REPORT_CARD' as const, label: 'Report card', description: 'Subject results and totals for a selected assessment.', Icon: GraduationCap }, { key: 'BONAFIDE' as const, label: 'Bonafide certificate', description: 'Certificate confirming the student’s enrollment.', Icon: FileBadge }]

export function StudentDocuments({ student }: { student: StudentProfile }) {
  const [previewLoading,setPreviewLoading]=useState(false)
  const previewRequest=useRef<AbortController|null>(null)
  useEffect(()=>()=>previewRequest.current?.abort(),[])
  const { canWrite } = usePermissions()
  const [rows, setRows] = useState<DocumentRow[]>([]), [loading, setLoading] = useState(true), [refresh, setRefresh] = useState(0)
  const [kind, setKind] = useState<Kind | null>(null), [enrollmentId, setEnrollmentId] = useState(''), [assessment, setAssessment] = useState(''), [purpose, setPurpose] = useState('')
  const [requestId, setRequestId] = useState(() => crypto.randomUUID()), [busy, setBusy] = useState(false), [document, setDocument] = useState<Document | null>(null)
  const enrollment = student.enrollments.find((record) => record.id === enrollmentId)
  useEffect(() => {
    let cancelled = false
    setLoading(true)
    void api<DocumentRow[]>(`/school/students/${student.id}/documents`).then((data) => { if (!cancelled) setRows(data) }).catch(() => undefined).finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [student.id, refresh])
  function open(value: Kind) {
    const current = student.enrollments.find((record) => record.is_active) ?? student.enrollments[0]
    setKind(value); setEnrollmentId(current?.id ?? ''); setAssessment(current?.results[0]?.assessment_name ?? ''); setPurpose(''); setRequestId(crypto.randomUUID())
  }
  async function generate() {
    if (!kind || !enrollment) return
    setBusy(true)
    try { setDocument(await api<Document>(`/school/students/${student.id}/documents`, { method: 'POST', body: JSON.stringify({ request_id: requestId, enrollment_id: enrollmentId, kind, assessment_name: kind === 'REPORT_CARD' ? assessment : null, purpose }) })); setKind(null); setRefresh((value) => value + 1); showToast('Document generated. Ready to print.', 'success') }
    catch { /* Retry retains the same request ID to avoid duplicate documents. */ } finally { setBusy(false) }
  }
  async function view(row: DocumentRow) {
    previewRequest.current?.abort(); const controller=new AbortController(); previewRequest.current=controller; setPreviewLoading(true)
    try { const value=await api<Document>(`/school/students/${student.id}/documents/${row.id}`,{signal:controller.signal}); if(!controller.signal.aborted)setDocument(value) } catch { /* Shared API toast; cancellation is silent. */ } finally { if(previewRequest.current===controller)setPreviewLoading(false) }
  }
  return <><Modal open={previewLoading} title="Document preview" onClose={()=>{previewRequest.current?.abort();setPreviewLoading(false)}}><DrawerSkeleton/></Modal><div className="mb-5 grid gap-3 sm:grid-cols-3">{kinds.map(({ key, label, description, Icon }) => <section key={key} className="rounded-xl border bg-white p-4"><Icon size={21} className="mb-3 text-[var(--color-primary)]" /><h2 className="text-sm font-semibold">{label}</h2><p className="mt-2 min-h-12 text-xs text-slate-500">{description}</p>{canWrite('documents') && <Button size="sm" className="mt-4" disabled={!student.enrollments.length} onClick={() => open(key)}>Generate</Button>}</section>)}</div><h2 className="mb-3 text-sm font-semibold">Generated documents</h2>{loading ? <TablePageSkeleton header={false} columns={4} rows={4}/> : <DataTable rows={rows} onRowClick={(row) => void view(row)} columns={[{ key: 'document_no', label: 'Document number' }, { key: 'kind', label: 'Document', render: (row) => kinds.find((item) => item.key === row.kind)?.label ?? row.kind }, { key: 'session_name', label: 'Session' }, { key: 'assessment_name', label: 'Assessment' }, { key: 'created_at', label: 'Generated', render: (row) => new Date(row.created_at).toLocaleDateString() }]} empty="No documents generated yet." />}
    <Modal open={!!kind} title={`Generate ${kinds.find((item) => item.key === kind)?.label.toLowerCase() ?? 'document'}`} onClose={() => { if (!busy) setKind(null) }}><form onSubmit={(event) => { event.preventDefault(); void generate() }}><fieldset disabled={busy} className="space-y-4"><label className="block text-xs text-slate-600">Academic session<Dropdown required className="mt-1 h-9 w-full rounded-lg border bg-white px-3 text-sm" value={enrollmentId} onChange={(event) => { const value = event.target.value; setEnrollmentId(value); setAssessment(student.enrollments.find((record) => record.id === value)?.results[0]?.assessment_name ?? ''); setRequestId(crypto.randomUUID()) }}>{student.enrollments.map((record) => <option key={record.id} value={record.id}>{record.session_name} · Class {record.class_name} / {record.section_name ?? '-'}</option>)}</Dropdown></label>{kind === 'REPORT_CARD' && <label className="block text-xs text-slate-600">Assessment<Dropdown required className="mt-1 h-9 w-full rounded-lg border bg-white px-3 text-sm" value={assessment} onChange={(event) => { setAssessment(event.target.value); setRequestId(crypto.randomUUID()) }}><option value="">Select assessment</option>{assessmentGroups(enrollment?.results ?? []).map((group) => <option key={group.name}>{group.name}</option>)}</Dropdown>{!enrollment?.results.length && <p className="mt-2 text-xs text-amber-700">Record subject results before generating a report card.</p>}</label>}{kind === 'BONAFIDE' && <label className="block text-xs text-slate-600">Purpose (optional)<Input className="mt-1" maxLength={500} value={purpose} onChange={(event) => { setPurpose(event.target.value); setRequestId(crypto.randomUUID()) }} placeholder="e.g. Scholarship application" /></label>}<p className="text-xs text-slate-500">A saved copy preserves the details shown at generation time. Aadhaar numbers are excluded.</p><div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setKind(null)}>Cancel</Button><Button disabled={busy || !enrollment || (kind === 'REPORT_CARD' && !assessment)}>{busy ? 'Generating...' : 'Generate document'}</Button></div></fieldset></form></Modal>
    {document && <PrintPreview title={kinds.find((item) => item.key === document.kind)?.label ?? 'Student document'} onClose={() => setDocument(null)}><StudentDocumentSheet document={document} /></PrintPreview>}
  </>
}

function StudentDocumentSheet({ document: item }: { document: Document }) {
  const details = [['Student', item.student_name], ['Admission number', item.admission_no], ['Session', item.session_name], ['Class / Section', `${item.class_name} / ${item.section_name ?? '-'}`], ['Roll number', item.roll_no], ['Date of birth', item.dob || 'Not provided']]
  return <div className={item.kind === 'ID_CARD' ? 'mx-auto max-w-[420px] rounded-xl border-2 border-slate-800 p-5' : 'space-y-6'}><header className="border-b border-slate-300 pb-4 text-center"><h2 className="text-xl font-semibold">{item.school_name}</h2><p className="mt-1 text-xs text-slate-500">{item.school_code}</p><h3 className="mt-3 text-sm font-semibold uppercase tracking-wider">{kinds.find((kind) => kind.key === item.kind)?.label}</h3></header><p className="my-4 flex justify-between gap-3 text-[11px] text-slate-500"><span>{item.document_no}</span><span>Issued: {item.issued_on}</span></p>
    {item.kind === 'ID_CARD' && <div className="mx-auto mb-5 flex h-20 w-20 items-center justify-center rounded-lg border border-dashed text-xs text-slate-400">Photo</div>}
    <dl className="grid grid-cols-2 gap-4">{details.map(([label, value]) => <div key={label}><dt className="text-[11px] text-slate-500">{label}</dt><dd className="mt-1 text-sm font-medium">{value}</dd></div>)}</dl>
    {item.kind === 'ID_CARD' && <div className="mt-4 border-t pt-3 text-xs"><p>Guardian: {item.guardian_name}</p><p className="mt-1">Contact: {item.guardian_phone}</p></div>}
    {item.kind === 'REPORT_CARD' && <><h3 className="mt-6 text-base font-semibold">{item.assessment_name}</h3><table className="mt-3 w-full text-left text-sm"><thead><tr className="border-y bg-slate-50 text-xs text-slate-500"><th className="py-3">Subject</th><th className="py-3 text-right">Obtained</th><th className="py-3 text-right">Maximum</th><th className="py-3 pl-4">Remarks</th></tr></thead><tbody>{item.results.map((result) => <tr key={result.subject_name} className="border-b"><td className="py-3">{result.subject_name}</td><td className="py-3 text-right tabular-nums">{result.marks_obtained}</td><td className="py-3 text-right tabular-nums">{result.maximum_marks}</td><td className="py-3 pl-4 text-xs">{result.remarks || '-'}</td></tr>)}</tbody><tfoot><tr><th className="pt-4">Total</th><td className="pt-4 text-right font-semibold">{item.total_obtained}</td><td className="pt-4 text-right font-semibold">{item.total_maximum}</td><td className="pt-4 pl-4 font-semibold">{item.percentage}%</td></tr></tfoot></table>{item.remarks && <p className="mt-4 text-sm">Academic remarks: {item.remarks}</p>}</>}
    {item.kind === 'BONAFIDE' && <div className="my-8 space-y-5 text-sm leading-8"><p>This is to certify that <strong>{item.student_name}</strong>, admission number <strong>{item.admission_no}</strong>, is recorded as a student of <strong>{item.school_name}</strong> in Class <strong>{item.class_name} / {item.section_name ?? '-'}</strong> for academic session <strong>{item.session_name}</strong>.</p>{item.purpose && <p>This certificate is issued for: {item.purpose}.</p>}</div>}
    <footer className="mt-10 flex items-end justify-between gap-5 border-t border-slate-300 pt-4 text-xs text-slate-500"><span>Prepared by {item.issued_by}</span><span className="min-w-36 border-t border-slate-400 pt-2 text-center">Authorised signatory / School seal</span></footer>
  </div>
}
