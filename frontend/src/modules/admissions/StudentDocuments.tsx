import { CertificatesPanel } from '../certificates/CertificatesPanel'
import type { StudentProfile } from './studentProfile'
export function StudentDocuments({student}:{student:StudentProfile}){return <CertificatesPanel recipient={{type:'STUDENT',id:student.id,name:student.full_name}} student={student}/>}
