import { CertificatesPanel } from '../certificates/CertificatesPanel'
import { ProfilePageSkeleton } from '../../components/ui/PageSkeletons'
import { StudentAttendanceTab } from '../attendance/StudentAttendanceTab'
import { usePermissions } from '../../core/permissions'
import { useCallback, useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { ArrowLeft, BookOpen, FileText, GraduationCap, Pencil, UserRound, Wallet } from 'lucide-react'
import { api } from '../../core/apiClient'
import { showToast } from '../../core/Toast'
import { PageHeader } from '../../components/ui/PageHeader'
import { Button } from '../../components/ui/Button'
import { Badge } from '../../components/ui/Badge'
import { ConfirmForm } from '../../components/ui/ConfirmForm'
import { StudentDocuments } from './StudentDocuments'
import { StudentInfo } from './StudentInfo'
import { StudentAcademic } from './StudentAcademic'
import { StudentMarks } from './StudentMarks'
import { StudentFees } from './StudentFees'
import { StudentInformationFields } from './StudentInformationFields'
import { informationDraft, informationPayload, placementLabel, statusLabel, type InformationDraft, type StudentProfile } from './studentProfile'

const tabs = [['info', 'Overview', UserRound], ['documents', 'Documents', FileText], ['academics', 'Academic History', GraduationCap], ['fees', 'Fees', Wallet], ['attendance', 'Attendance', BookOpen], ['marks', 'Assessment Results', BookOpen]] as const
export function StudentProfilePage() {
  const { role, canRead, canWrite } = usePermissions()
  const { studentId = '' } = useParams()
  const [params, setParams] = useSearchParams()
  const availableTabs = tabs.filter(([key]) => (role!=='FEE_COLLECTOR'||key!=='academics') && (key === 'info' || canRead(({ attendance: 'attendance', fees: 'fees', marks: 'student_academics', academics: 'student_profile', documents: 'documents' } as Record<string, string>)[key])))
  const tab = availableTabs.some(([key]) => key === params.get('tab')) ? params.get('tab')! : 'info'
  const [student, setStudent] = useState<StudentProfile | null>(null)
  const [loading, setLoading] = useState(true)
  const [draft, setDraft] = useState<InformationDraft | null>(null)
  const [busy, setBusy] = useState(false)
  const [refresh, setRefresh] = useState(0)
  useEffect(() => {
    let cancelled = false
    setLoading(true); setDraft(null)
    void api<StudentProfile>(`/school/students/${studentId}`).then((data) => { if (!cancelled) setStudent(data) }).catch(() => { if (!cancelled) setStudent(null) }).finally(() => { if (!cancelled) setLoading(false) })
    return () => { cancelled = true }
  }, [studentId, refresh])
  const reload = useCallback(() => setRefresh((value) => value + 1), [])
  async function save() {
    if (!draft) return
    setBusy(true)
    try { setStudent(await api<StudentProfile>(`/school/students/${studentId}/profile`, { method: 'PATCH', body: JSON.stringify(informationPayload(draft)) })); setDraft(null); showToast('Student details updated.', 'success') }
    catch { /* Shared API error toast. */ } finally { setBusy(false) }
  }
  if (loading) return <ProfilePageSkeleton documents={params.get('tab')==='documents'} />
  if (!student) return <div className="rounded-xl border bg-white p-6"><p className="text-sm text-slate-500">Student profile could not be loaded.</p><Link className="mt-3 inline-block text-sm text-[var(--color-primary)]" to="/students">Back to students</Link><Button variant="ghost" className="ml-3" onClick={reload}>Retry</Button></div>
  const current = student.enrollments.find((record) => record.is_active) ?? student.enrollments[0]
  return <><Link to="/students" className="mb-4 inline-flex items-center gap-1 text-xs text-slate-500 hover:text-slate-800"><ArrowLeft size={14} />Back to students</Link><PageHeader title={student.full_name} description={`Student profile · ${student.admission_no}`} action={canWrite('student_profile') ? <Button variant="secondary" onClick={() => { setParams({ tab: 'info' }); setDraft(informationDraft(student)) }}><Pencil size={14} className="mr-2" />Edit details</Button> : undefined} />
    <section className="mb-5 flex flex-wrap items-center gap-4 rounded-xl border bg-white p-4"><div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full text-base font-semibold text-white" style={{ background: 'var(--color-primary)' }}>{student.full_name.split(/\s+/).slice(0, 2).map((part) => part[0]).join('')}</div><div className="min-w-0 flex-1"><p className="text-sm font-semibold">{student.full_name}</p><p className="mt-1 text-xs text-slate-500">{current ? `Session ${current.session_name} · Class ${placementLabel(current)} · Roll ${current.roll_no}` : 'No enrollment recorded'}</p></div>{current && <Badge tone={current.status === 'ACTIVE' ? 'success' : 'neutral'}>{statusLabel(current.status)}</Badge>}</section>
    <nav aria-label="Student profile tabs" className="mb-5 flex gap-1 overflow-x-auto rounded-xl border bg-white p-1.5">{availableTabs.map(([key, label, Icon]) => <button key={key} type="button" aria-current={tab === key ? 'page' : undefined} onClick={() => { setParams({ tab: key }); setDraft(null) }} className={`inline-flex shrink-0 items-center gap-2 rounded-lg px-3 py-2 text-sm transition ${tab === key ? 'bg-slate-100 font-medium text-[var(--color-primary)]' : 'text-slate-500 hover:bg-slate-50 hover:text-slate-800'}`}><Icon size={15} />{label}</button>)}</nav>
    {tab === 'info' && (draft && canWrite('student_profile') ? <ConfirmForm confirm onSubmit={(event) => { event.preventDefault(); void save() }}><fieldset disabled={busy}><StudentInformationFields value={draft} onChange={setDraft} mandatory={student.profile_complete} /><div className="mt-4 flex justify-end gap-2"><Button type="button" variant="secondary" onClick={() => setDraft(null)}>Cancel</Button><Button disabled={busy}>{busy ? 'Saving...' : 'Save student details'}</Button></div></fieldset></ConfirmForm> : <StudentInfo key={student.id} student={student} />)}
    {tab==='info'&&canRead('documents')&&<section className="mt-5 rounded-xl border bg-white p-4"><CertificatesPanel compact recipient={{type:'STUDENT',id:student.id,name:student.full_name}}/></section>}
    {tab === 'documents' && <StudentDocuments key={student.id} student={student} />}
    {tab === 'academics' && <StudentAcademic studentId={student.id} records={student.enrollments} onChanged={reload} />}
    {tab === 'attendance' && canRead('attendance') && <StudentAttendanceTab studentId={student.id} />}
    {tab === 'marks' && canRead('student_academics') && <StudentMarks studentId={student.id} records={student.enrollments} onChanged={reload} />}
    {tab === 'fees' && canRead('fees') && <StudentFees studentId={student.id} admissionNo={student.admission_no} activeSession={student.enrollments.find((record) => record.is_active)?.academic_session_id ?? ''} />}
  </>
}
