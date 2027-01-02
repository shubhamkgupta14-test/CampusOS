import { useCallback } from 'react'
import { useAuth } from './AuthContext'

export const staffRoles = ['CLASS_TEACHER', 'OFFICE_CLERK', 'FEE_COLLECTOR', 'ACADEMIC_CONTROLLER', 'VIEWER'] as const
export type SchoolRole = 'GLOBAL_ADMIN' | typeof staffRoles[number]
export type Role = 'ROOT' | SchoolRole
export const roleLabel = (role: string) => role.split('_').map((part) => part[0] + part.slice(1).toLowerCase()).join(' ')
const read: Record<string,string[]> = {"CLASS_TEACHER": ["dashboard", "sessions", "classes", "subjects", "students", "student_profile", "student_academics", "teachers", "teacher_profile", "attendance", "timetable", "fees", "fee_structures", "documents", "events"], "OFFICE_CLERK": ["dashboard", "sessions", "classes", "subjects", "students", "student_profile", "teachers", "teacher_profile", "admissions", "documents", "fee_structures", "fees", "events"], "FEE_COLLECTOR": ["dashboard", "sessions", "classes", "students", "student_profile", "fees", "fee_structures", "fee_collection", "documents", "events"], "ACADEMIC_CONTROLLER": ["dashboard", "sessions", "classes", "subjects", "students", "student_profile", "student_academics", "teachers", "teacher_profile", "attendance", "timetable", "promotion", "fees", "fee_structures", "documents", "events", "session_management"], "VIEWER": ["dashboard", "sessions", "classes", "subjects", "students", "student_profile", "student_academics", "teachers", "teacher_profile", "admissions", "attendance", "timetable", "fees", "fee_structures", "fee_collection", "documents", "events"]}
const write:Record<string,string[]> = {"CLASS_TEACHER": ["attendance", "student_academics", "document_issuance"], "OFFICE_CLERK": ["admissions", "student_profile", "teacher_profile", "document_issuance"], "FEE_COLLECTOR": ["fee_collection", "document_issuance"], "ACADEMIC_CONTROLLER": ["events", "sessions", "classes", "subjects", "timetable", "promotion", "student_academics", "document_issuance", "fee_structures", "teaching_assignments", "session_management"], "VIEWER": []}
export function can(role: string | undefined, resource: string, editing = false) { if (resource === 'student_results') resource = 'student_academics'; return !!role && (role === 'GLOBAL_ADMIN' || (editing ? write : read)[role]?.includes(resource) === true) }
export function usePermissions(){const {user}=useAuth();const role=user?.role;const canRead=useCallback((resource:string)=>can(role,resource),[role]);const canWrite=useCallback((resource:string)=>can(role,resource,true),[role]);return {role,canRead,canWrite}}
export function pageResource(path: string) {
 if (path === '/certificates'||path === '/documents') return 'documents'
 if (path === '/audit-logs' || path === '/data-explorer' || path === '/data-migration') return 'admin_tools'
 if (path === '/sessions') return 'session_management'
 if (path.startsWith('/sessions/rollover')) return 'promotion'
 if (path.startsWith('/fees/structures')) return 'fee_structures'
 if (/^\/students\/[^/]+/.test(path)) return 'student_profile'
 return ({ sections: 'classes', profile: 'self' } as Record<string, string>)[path.split('/')[1]] ?? path.split('/')[1]
}

export function canGenerateDocument(role:string|undefined,recipientType:string,type:string){
 if(type==='FEE_RECEIPT')return false
 if(['GLOBAL_ADMIN','ACADEMIC_CONTROLLER','OFFICE_CLERK'].includes(role??''))return true
 return recipientType==='STUDENT'&&(role==='CLASS_TEACHER'&&type==='REPORT_CARD'||role==='FEE_COLLECTOR'&&type==='NO_DUES')
}
export function canReadDocument(role:string|undefined,type:string){return ['GLOBAL_ADMIN','ACADEMIC_CONTROLLER','OFFICE_CLERK','VIEWER'].includes(role??'')||role==='CLASS_TEACHER'&&type==='REPORT_CARD'||role==='FEE_COLLECTOR'&&['FEE_RECEIPT','NO_DUES'].includes(type)}

for (const role of ['OFFICE_CLERK','ACADEMIC_CONTROLLER']) {read[role].push('document_uploads');write[role].push('document_uploads')}
