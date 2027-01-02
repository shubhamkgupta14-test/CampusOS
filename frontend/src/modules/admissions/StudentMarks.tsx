import { AssessmentModal } from './AssessmentModal'
import { resultGrade } from '../certificates/types'
import { Badge } from '../../components/ui/Badge'
import { usePermissions } from '../../core/permissions'
import { useState } from 'react'
import { ChevronDown } from 'lucide-react'
import { api } from '../../core/apiClient'
import { showToast } from '../../core/Toast'
import { DataTable } from '../../components/ui/DataTable'
import { Button } from '../../components/ui/Button'
import { assessmentGroups, type AcademicRecord, type ResultRecord } from './studentProfile'

export function StudentMarks({ studentId, records, onChanged }: { studentId: string; records: AcademicRecord[]; onChanged: () => void }) {
  const { canWrite } = usePermissions()
  const [entry,setEntry]=useState<{record:AcademicRecord;assessment:string}|null>(null)
  function open(record:AcademicRecord,result?:ResultRecord){setEntry({record,assessment:result?.assessment_name??''})}
  async function remove(result: ResultRecord) {
    try { await api(`/school/students/${studentId}/results/${result.id}`, { method: 'DELETE' }); onChanged(); showToast('Result deleted.', 'success') } catch { /* API toast. */ }
  }
  return <><div className="space-y-4">{records.map((record) => <details key={record.id} open={record.is_active} className="group rounded-xl border bg-white"><summary className="flex cursor-pointer list-none items-center justify-between gap-3 p-4"><div><h2 className="text-sm font-semibold">Session {record.session_name}</h2><p className="mt-1 text-xs text-slate-500">Class {record.class_name} / {record.section_name ?? '-'} / {record.results.length} subject results</p></div><ChevronDown size={16} className="text-slate-400 transition group-open:rotate-180" /></summary><div className="space-y-3 border-t p-4"><div className="flex justify-end">{canWrite('student_results') && <Button size="sm" onClick={() => open(record)}>Add result</Button>}</div>{assessmentGroups(record.results).map((assessment, index) => <details key={assessment.name} open={record.is_active && index === 0} className="rounded-lg border"><summary className="flex cursor-pointer items-center justify-between gap-3 bg-slate-50 px-4 py-3 text-sm font-medium"><span>{assessment.name}</span><span className="text-xs font-normal tabular-nums text-slate-500">{assessment.obtained} / {assessment.maximum} / {assessment.maximum ? (assessment.obtained / assessment.maximum * 100).toFixed(2) : '0'}%</span></summary><div className="p-3"><DataTable rows={assessment.rows} searchable={false} filtersEnabled={false} columns={[{ key: 'subject_name', label: 'Subject' }, { key: 'maximum_marks', label: 'Maximum' }, { key: 'marks_obtained', label: 'Obtained' }, { key: 'grade', label: 'Grade', value:r=>resultGrade(r.marks_obtained,r.maximum_marks),render:r=><Badge tone={Number(r.marks_obtained)/Number(r.maximum_marks)>=.33?'success':'danger'}>{resultGrade(r.marks_obtained,r.maximum_marks)}</Badge> }]} onEdit={canWrite('student_results') ? (result) => open(record, result) : undefined} onDelete={canWrite('student_results') ? (result) => void remove(result) : undefined} /></div></details>)}{!record.results.length && <p className="text-sm text-slate-500">No assessments recorded for this session.</p>}</div></details>)}{!records.length && <p className="rounded-xl border bg-white p-6 text-sm text-slate-500">No session enrollments available.</p>}</div>{entry&&<AssessmentModal studentId={studentId} record={entry.record} initialAssessment={entry.assessment} onClose={()=>setEntry(null)} onSaved={()=>{setEntry(null);onChanged()}}/>}</>
}
