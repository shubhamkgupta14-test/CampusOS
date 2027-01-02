import { FieldLabel } from '../../components/ui/FieldLabel'
import { UploadedDocuments } from '../uploads/UploadedDocuments'
import { useRef, useState, type FormEvent } from 'react'
import { CreditCard, FileBadge, GraduationCap } from 'lucide-react'
import { CertificatesPanel } from '../certificates/CertificatesPanel'
import { CertificateSheet } from '../certificates/CertificateSheet'
import { documentLabel, type Certificate } from '../certificates/types'
import { canGenerateDocument, usePermissions } from '../../core/permissions'
import { api } from '../../core/apiClient'
import { Button } from '../../components/ui/Button'
import { Modal } from '../../components/ui/Modal'
import { Dropdown } from '../../components/ui/Dropdown'
import { Input } from '../../components/ui/Input'
import { PrintPreview } from '../../components/ui/PrintPreview'
import { assessmentGroups, type StudentProfile } from './studentProfile'

type Kind='ID_CARD'|'REPORT_CARD'|'BONAFIDE'
const cards=[{kind:'ID_CARD' as const,label:'Student ID card',description:'Confirm the session, class, section and roll number.',Icon:CreditCard},{kind:'REPORT_CARD' as const,label:'Report card',description:'Generate a report for a recorded assessment or exam.',Icon:GraduationCap},{kind:'BONAFIDE' as const,label:'Bonafide certificate',description:'Confirm enrollment with an optional purpose and issue date.',Icon:FileBadge}]
export function StudentDocuments({student}:{student:StudentProfile}){
 const {role}=usePermissions()
 const [kind,setKind]=useState<Kind|null>(null),[revision,setRevision]=useState(0),[preview,setPreview]=useState<Certificate|null>(null)
 return <><div className="mb-5 grid gap-3 sm:grid-cols-3">{cards.map(({kind,label,description,Icon})=><section key={kind} className="flex min-h-[184px] flex-col rounded-xl border border-slate-200 bg-white p-4"><Icon size={21} className="mb-3 text-[var(--color-primary)]"/><h2 className="text-sm font-semibold">{label}</h2><p className="mb-4 mt-2 flex-1 text-xs leading-5 text-slate-500">{description}</p>{canGenerateDocument(role,'STUDENT',kind)&&<Button type="button" size="sm" variant="secondary" disabled={!student.enrollments.length} onClick={()=>setKind(kind)}>Generate</Button>}</section>)}</div><CertificatesPanel recipient={{type:'STUDENT',id:student.id,name:student.full_name}} student={student} externalRefresh={revision} heading="Generated documents"/><UploadedDocuments recipientType="STUDENT" recipientId={student.id}/>{kind&&<StudentDocumentModal student={student} kind={kind} onClose={()=>setKind(null)} onGenerated={value=>{setKind(null);setPreview(value);setRevision(n=>n+1)}}/>}{preview&&<PrintPreview size="xl" title={documentLabel(preview.certificate_type)} onClose={()=>setPreview(null)}><CertificateSheet document={preview}/></PrintPreview>}</>
}
function StudentDocumentModal({student,kind,onClose,onGenerated}:{student:StudentProfile;kind:Kind;onClose:()=>void;onGenerated:(value:Certificate)=>void}){
 const {role}=usePermissions()
 const today=new Date().toLocaleDateString('en-CA')
 const [enrollmentId,setEnrollmentId]=useState(student.enrollments.find(e=>e.is_active&&e.end_date>=today)?.id??student.enrollments[0]?.id??''),[assessment,setAssessment]=useState(''),[purpose,setPurpose]=useState(''),[issueDate,setIssueDate]=useState(today),[orientation,setOrientation]=useState('LANDSCAPE'),[includeQr,setIncludeQr]=useState(false),[busy,setBusy]=useState(false)
 const requests=useRef<Record<string,string>>({})
 const enrollment=student.enrollments.find(e=>e.id===enrollmentId)
 const assessmentNames=[...new Set([...(enrollment?.assessment_names??[]),...assessmentGroups(enrollment?.results??[]).map(group=>group.name)])]
 async function generate(event:FormEvent<HTMLFormElement>){
  event.preventDefault()
  if(busy||!event.currentTarget.checkValidity()||!enrollment||!canGenerateDocument(role,'STUDENT',kind)||(kind==='REPORT_CARD'&&!assessment))return
  setBusy(true)
  const values={recipient_type:'STUDENT',student_id:student.id,academic_session_id:enrollment.academic_session_id,certificate_type:kind,assessment_name:kind==='REPORT_CARD'?assessment:null,purpose:kind==='BONAFIDE'?purpose:'',issue_date:kind==='BONAFIDE'?issueDate:null,...(kind==='ID_CARD'?{orientation,include_qr:includeQr}:{})}
  const key=JSON.stringify(values),requestId=requests.current[key]??crypto.randomUUID();requests.current[key]=requestId
  try{const value=await api<Certificate>('/school/certificates',{method:'POST',body:JSON.stringify({...values,request_id:requestId})});delete requests.current[key];onGenerated(value)}catch{/* Shared toast; retain the same request ID for retry. */}finally{setBusy(false)}
 }
 return <Modal open size="md" title={`Generate ${cards.find(card=>card.kind===kind)?.label.toLowerCase()}`} onClose={()=>{if(!busy)onClose()}}><p className="mb-4 text-sm font-medium">{student.full_name}<span className="ml-2 text-xs font-normal text-slate-500">{student.admission_no}</span></p><form onSubmit={e=>void generate(e)}><fieldset disabled={busy} className="space-y-4"><FieldLabel className="block text-xs font-medium text-slate-600">Academic session<Dropdown required className="mt-1 h-9 rounded-lg border px-3" value={enrollmentId} onChange={e=>{setEnrollmentId(e.target.value);setAssessment('')}}>{student.enrollments.map(e=><option key={e.id} value={e.id}>{e.session_name}</option>)}</Dropdown></FieldLabel>{enrollment&&<dl className="grid grid-cols-1 gap-3 sm:grid-cols-2 rounded-lg border bg-slate-50 p-3 text-sm"><div><dt className="text-xs text-slate-500">Class / section</dt><dd className="mt-1">{enrollment.class_name} / {enrollment.section_name||'-'}</dd></div><div><dt className="text-xs text-slate-500">Roll number</dt><dd className="mt-1 tabular-nums">{enrollment.roll_no}</dd></div></dl>}{kind==='ID_CARD'&&<><FieldLabel className="block text-xs font-medium text-slate-600">Card layout<Dropdown className="mt-1 h-9 rounded-lg border px-3" value={orientation} onChange={e=>setOrientation(e.target.value)}><option value="LANDSCAPE">Landscape (85.6 x 54 mm)</option><option value="PORTRAIT">Portrait (54 x 85.6 mm)</option></Dropdown></FieldLabel><FieldLabel className="flex items-center gap-2 text-xs text-slate-600"><input type="checkbox" checked={includeQr} onChange={e=>setIncludeQr(e.target.checked)}/>Include admission number QR code</FieldLabel></>}{kind==='REPORT_CARD'&&<FieldLabel className="block text-xs font-medium text-slate-600">Assessment / exam<Dropdown required className="mt-1 h-9 rounded-lg border px-3" value={assessment} onChange={e=>setAssessment(e.target.value)}><option value="">Select assessment or exam</option>{assessmentNames.map(name=><option key={name} value={name}>{name}</option>)}</Dropdown>{!assessmentNames.length&&<p className="mt-2 text-xs text-amber-700">No recorded assessments in this session.</p>}</FieldLabel>}{kind==='BONAFIDE'&&<><FieldLabel className="block text-xs font-medium text-slate-600">Purpose (optional)<Input className="mt-1" maxLength={500} value={purpose} onChange={e=>setPurpose(e.target.value)} placeholder="For example, scholarship application"/></FieldLabel><FieldLabel className="block text-xs font-medium text-slate-600">Issue date<Input required className="mt-1" type="date" value={issueDate} onChange={e=>setIssueDate(e.target.value)}/></FieldLabel></>}<p className="text-xs leading-5 text-slate-500">Generation saves a frozen copy. View and Print will continue to use these details after promotion.</p><div className="flex justify-end gap-2"><Button type="button" variant="secondary" onClick={onClose}>Cancel</Button><Button disabled={busy||!enrollment||(kind==='REPORT_CARD'&&!assessment)}>{busy?'Generating...':'Generate document'}</Button></div></fieldset></form></Modal>
}
