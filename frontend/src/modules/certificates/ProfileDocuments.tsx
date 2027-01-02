import {useState,type ReactNode} from 'react'
import {Upload} from 'lucide-react'
import {Button} from '../../components/ui/Button'
import {usePermissions} from '../../core/permissions'
import {UploadedDocuments} from '../uploads/UploadedDocuments'
import type {StudentProfile} from '../admissions/studentProfile'
import type {Recipient} from './types'
import {CertificatesPanel} from './CertificatesPanel'

/** Profile actions stay above both independent document histories and their skeletons. */
export function ProfileDocuments({recipient,student,externalRefresh=0,children}:{recipient:Recipient;student?:StudentProfile;externalRefresh?:number;children?:ReactNode}){
 const {role,canWrite}=usePermissions()
 const [uploadOpen,setUploadOpen]=useState(false)
 const canUpload=['GLOBAL_ADMIN','OFFICE_CLERK','ACADEMIC_CONTROLLER'].includes(role??'')&&canWrite('document_uploads')
 return <CertificatesPanel recipient={recipient} student={student} externalRefresh={externalRefresh} heading="Documents"
  headerActions={canUpload?<Button variant="secondary" onClick={()=>setUploadOpen(true)}><Upload size={15} className="mr-2"/>Upload document</Button>:undefined}
  beforeHistory={<>{children}<UploadedDocuments recipientType={recipient.type} recipientId={recipient.id} open={uploadOpen} onOpenChange={setUploadOpen} hideUploadButton/><h2 className="mb-3 mt-6 text-sm font-semibold">Issued documents</h2></>}/>
}
