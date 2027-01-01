import { CertificatesPanel } from '../certificates/CertificatesPanel'
import { ProfilePageSkeleton } from '../../components/ui/PageSkeletons'
import { usePermissions } from '../../core/permissions'
import { useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { Eye, EyeOff, ArrowLeft, BriefcaseBusiness, CalendarDays, FileText, Pencil, UserRound } from 'lucide-react'
import { api } from '../../core/apiClient'
import { PageHeader } from '../../components/ui/PageHeader'
import { Button } from '../../components/ui/Button'
import { ProfilePhoto } from '../../components/ui/ProfilePhoto'
import { TeacherSchedule } from './TeacherSchedule'
import { TeacherForm, TeacherSection } from './TeacherForm'
import { TeacherDocuments } from './TeacherDocuments'
import type { Lookup, TeacherDetails } from './teacherProfile'

const tabs = [['info', 'Overview', UserRound], ['experience', 'Experience', BriefcaseBusiness], ['schedule', 'Teaching & Schedule', CalendarDays], ['documents', 'Documents', FileText]] as const
export function TeacherProfilePage() {
  const { role, canRead, canWrite } = usePermissions()
  const [reveal,setReveal] = useState(false)
  const canReveal = role === 'GLOBAL_ADMIN' || role === 'OFFICE_CLERK'
  const { teacherId = '' } = useParams(), [params, setParams] = useSearchParams()
  useEffect(() => { setReveal(false) }, [teacherId])
  const availableTabs = tabs.filter(([key]) => key !== 'schedule' || canRead('timetable'))
  const tab = availableTabs.some(([key]) => key === params.get('tab')) ? params.get('tab')! : 'info'
  const [teacher, setTeacher] = useState<TeacherDetails | null>(null), [classes, setClasses] = useState<Lookup[]>([]), [subjects, setSubjects] = useState<Lookup[]>([]), [sections, setSections] = useState<Lookup[]>([]), [loading, setLoading] = useState(true), [editing, setEditing] = useState(params.get('edit') === '1'), [refresh, setRefresh] = useState(0)
  useEffect(() => { let cancelled = false; setLoading(true); void Promise.all([api<TeacherDetails>(`/school/teachers/${teacherId}`), api<Lookup[]>('/school/setup/classes'), api<Lookup[]>('/school/setup/subjects'), api<Lookup[]>('/school/setup/sections')]).then(([data, c, sub, sec]) => { if (!cancelled) { setTeacher(data); setClasses(c); setSubjects(sub); setSections(sec) } }).catch(() => { if (!cancelled) setTeacher(null) }).finally(() => { if (!cancelled) setLoading(false) }); return () => { cancelled = true } }, [teacherId, refresh])
  if (loading) return <ProfilePageSkeleton teacher />
  if (!teacher) return <section className="rounded-xl border bg-white p-5"><p className="text-sm text-slate-500">Teacher profile could not be loaded.</p><Link to="/teachers" className="mt-3 inline-block text-sm text-[var(--color-primary)]">Back to teachers</Link></section>
  const profile = teacher.profile
  const eligible = classes.filter((item) => teacher.eligible_class_ids === null || teacher.eligible_class_ids.includes(item.id)).map((item) => item.name).join(', ')
  const subjectNames = subjects.filter((item) => teacher.subject_ids.includes(item.id)).map((item) => item.name).join(', ')
  return <><Link to="/teachers" className="mb-4 inline-flex items-center gap-1 text-xs text-slate-500"><ArrowLeft size={14} />Back to teachers</Link><PageHeader title={teacher.full_name} description={`${teacher.employee_code} · ${profile.designation || 'Teacher'}`} action={canWrite('teacher_profile') ? <Button variant="secondary" onClick={() => { setParams({ tab: 'info' }); setEditing(true) }}><Pencil size={14} className="mr-2" />Edit details</Button> : undefined} /><nav aria-label="Teacher profile tabs" className="mb-5 flex gap-1 overflow-x-auto rounded-xl border bg-white p-1.5">{availableTabs.map(([key, label, Icon]) => <button type="button" key={key} aria-current={tab === key ? 'page' : undefined} className={`inline-flex shrink-0 items-center gap-2 rounded-lg px-3 py-2 text-sm ${tab === key ? 'bg-slate-100 font-medium text-[var(--color-primary)]' : 'text-slate-500 hover:bg-slate-50'}`} onClick={() => { setParams({ tab: key }); setEditing(false) }}><Icon size={15} />{label}</button>)}</nav>
    {tab === 'info' && (editing && canWrite('teacher_profile') ? <TeacherForm key={teacher.id} teacher={teacher} classes={classes} sections={sections} subjects={subjects} onSaved={() => { setEditing(false); setRefresh((value) => value + 1) }} onCancel={() => setEditing(false)} /> : <div className="space-y-4"><ProfilePhoto name={teacher.full_name} />{canReveal && <div className="flex justify-end"><Button variant="ghost" size="sm" onClick={()=>setReveal(!reveal)}>{reveal ? <EyeOff size={14} className="mr-2"/> : <Eye size={14} className="mr-2"/>}{reveal ? 'Hide Aadhaar number' : 'Show Aadhaar number'}</Button></div>}<TeacherSection title="Teacher information"><Value label="Aadhaar" value={teacher.profile.aadhaar ? reveal && canReveal ? teacher.profile.aadhaar : `\u2022\u2022\u2022\u2022 \u2022\u2022\u2022\u2022 ${teacher.profile.aadhaar.slice(-4)}` : null} /><Value label="Full name" value={teacher.full_name} /><Value label="Employee ID" value={teacher.employee_code} /><Value label="Email" value={teacher.email} /><Value label="Phone" value={teacher.phone} /><Value label="Date of birth" value={profile.dob} /><Value label="Gender" value={profile.gender} /></TeacherSection><TeacherSection title="Employment and qualifications"><Value label="Joining date" value={profile.joining_date} /><Value label="Designation" value={profile.designation} /><Value label="Employment type" value={profile.employment_type?.replaceAll('_', ' ')} /><Value label="Qualifications" value={profile.qualifications} /><Value label="Specialization" value={profile.specialization} /></TeacherSection><TeacherSection title="Teaching assignments"><Value label="Classes eligible to teach" value={eligible || 'No eligible classes'} /><Value label="Subjects" value={subjectNames || 'No subjects assigned'} /><Value label="Class teacher for" value={teacher.assigned_class_id ? `${classes.find((item) => item.id === teacher.assigned_class_id)?.name ?? '-'} / ${sections.find((item) => item.id === teacher.assigned_section_id)?.name ?? '-'}` : 'Not assigned'} /></TeacherSection><TeacherSection title="Contact and medical information"><Value label="Address" value={profile.address} /><Value label="Blood group" value={profile.blood_group} /><Value label="Emergency contact" value={profile.emergency_contact_name} /><Value label="Emergency phone" value={profile.emergency_contact_phone} /></TeacherSection></div>)}
    {tab === 'experience' && <div className="space-y-3">{profile.experience?.length ? profile.experience.map((item, index) => <details key={index} open className="rounded-xl border bg-white"><summary className="cursor-pointer p-4 text-sm font-semibold">{item.school_name}<span className="ml-3 text-xs font-normal text-slate-500">{item.start_year}–{item.end_year ?? 'Present'}</span></summary><dl className="grid gap-4 border-t p-4 sm:grid-cols-2"><Value label="Designation" value={item.designation} /><Value label="Subjects taught" value={item.subjects} /><Value label="Remarks" value={item.remarks} /></dl></details>) : <p className="rounded-xl border bg-white p-5 text-sm text-slate-500">No previous experience recorded.</p>}</div>}
    {tab === 'schedule' && canRead('timetable') && <div className="space-y-4"><TeacherSection title="Teaching eligibility"><Value label="Classes" value={eligible || 'No eligible classes'} /><Value label="Subjects" value={subjectNames || 'Not assigned'} /></TeacherSection><TeacherSchedule lessons={teacher.schedule} /></div>}
    {tab==='info'&&canRead('documents')&&<section className="mt-5 rounded-xl border bg-white p-4"><CertificatesPanel compact recipient={{type:'TEACHER',id:teacher.id,name:teacher.full_name}}/></section>}
    {tab === 'documents' && <TeacherDocuments key={teacher.id} teacherId={teacher.id} teacherName={teacher.full_name} />}
  </>
}

function Value({ label, value }: { label: string; value?: string | null }) { return <div><dt className="text-xs text-slate-500">{label}</dt><dd className="mt-1 whitespace-pre-wrap text-sm text-slate-800">{value || 'Not provided'}</dd></div> }
