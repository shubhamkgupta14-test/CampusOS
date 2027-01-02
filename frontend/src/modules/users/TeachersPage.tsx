import { ClassBadge } from '../../components/ui/Badge'
import { TablePageSkeleton } from '../../components/ui/PageSkeletons'
import { usePermissions } from '../../core/permissions'
import { Plus } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../../core/apiClient'
import { showToast } from '../../core/Toast'
import { Button } from '../../components/ui/Button'
import { DataTable } from '../../components/ui/DataTable'
import { Modal } from '../../components/ui/Modal'
import { PageHeader } from '../../components/ui/PageHeader'
import { TeacherForm } from './TeacherForm'
import type { Lookup, TeacherRecord } from './teacherProfile'

export function TeachersPage() {
 const [pageLoading,setPageLoading] = useState(true)
  const { canWrite } = usePermissions()
  const navigate = useNavigate()
  const [rows, setRows] = useState<TeacherRecord[]>([]), [subjects, setSubjects] = useState<Lookup[]>([]), [classes, setClasses] = useState<Lookup[]>([]), [sections, setSections] = useState<Lookup[]>([]), [open, setOpen] = useState(false)
  async function load() { const [teachers, sub, c, sec] = await Promise.all([api<TeacherRecord[]>('/school/teachers'), api<Lookup[]>('/school/setup/subjects'), api<Lookup[]>('/school/setup/classes'), api<Lookup[]>('/school/setup/sections')]); setRows(teachers); setSubjects(sub); setClasses(c); setSections(sec) }
  useEffect(() => { void load().catch(() => undefined).finally(() => setPageLoading(false)) }, [])
  const eligible = (row: TeacherRecord) => row.eligible_class_sections ? row.eligible_class_sections.map(scope=>`${classes.find(c=>c.id===scope.class_id)?.name??'-'} ${sections.find(sec=>sec.id===scope.section_id)?.name??'-'}`) : classes.filter((item) => row.eligible_class_ids === null || row.eligible_class_ids.includes(item.id)).map((item) => item.name)
  async function remove(row: TeacherRecord) { try { await api(`/school/teachers/${row.id}`, { method: 'DELETE' }); showToast('Teacher deleted.', 'success'); await load() } catch { /* API toast. */ } }

 if (pageLoading) return <TablePageSkeleton variant="teachers" columns={5+(canWrite('teacher_profile')||canWrite('teachers')?1:0)} />
  return <><PageHeader title="Teachers" description="Teacher profiles, teaching eligibility and class-teacher assignments" action={canWrite('teacher_profile') ? <Button onClick={() => setOpen(true)}><Plus size={15} className="mr-2" />Add teacher</Button> : undefined} /><DataTable inlineFilters={['eligible','section']} rows={rows} filters={[{ key: 'eligible', label: 'Class', value: (row) => eligible(row).length ? eligible(row) : ['-'] }, { key: 'section', label: 'Section', value: (row) => row.eligible_class_sections?.map(scope=>sections.find(item=>item.id===scope.section_id)?.name??'-')??[sections.find(item=>item.id===row.assigned_section_id)?.name??'-'] }, { key: 'subjects', label: 'Subject', value: (row) => row.subject_ids.map((id) => subjects.find((item) => item.id === id)?.name ?? '-') }]} onRowClick={(row) => navigate(`/teachers/${row.id}`)} onEdit={canWrite('teacher_profile') ? (row) => navigate(`/teachers/${row.id}?edit=1`) : undefined} onDelete={canWrite('teachers') ? (row) => void remove(row) : undefined} columns={[{ key: 'employee_code', label: 'Employee ID' }, { key: 'full_name', label: 'Teacher' }, { key: 'email', label: 'Email' }, { key: 'phone', label: 'Phone' }, { key: 'teaching_classes', label: 'Classes to teach', render: (row) => <div className="flex flex-wrap gap-1">{eligible(row).map(name=><ClassBadge key={name}>{name}</ClassBadge>)}</div> }]} /><Modal open={open} title="Add teacher" size="lg" onClose={() => setOpen(false)}>{open && <TeacherForm classes={classes} sections={sections} subjects={subjects} onSaved={() => { setOpen(false); void load().catch(() => undefined) }} onCancel={() => setOpen(false)} />}</Modal></>
}
