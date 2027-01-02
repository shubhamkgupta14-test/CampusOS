import {ProfileDocuments} from '../certificates/ProfileDocuments'
export function TeacherDocuments({teacherId,teacherName}:{teacherId:string;teacherName?:string}){return <ProfileDocuments recipient={{type:'TEACHER',id:teacherId,name:teacherName}}/>}
