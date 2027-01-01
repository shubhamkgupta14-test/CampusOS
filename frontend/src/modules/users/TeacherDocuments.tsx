import { CertificatesPanel } from '../certificates/CertificatesPanel'
export function TeacherDocuments({teacherId,teacherName}:{teacherId:string;teacherName?:string}){return <CertificatesPanel recipient={{type:'TEACHER',id:teacherId,name:teacherName}}/>}
