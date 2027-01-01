import { useTheme } from './ThemeProvider'
import { useCallback } from 'react'
import { useAuth } from './AuthContext'

export const staffRoles = ['CLASS_TEACHER', 'OFFICE_CLERK', 'FEE_COLLECTOR', 'ACADEMIC_CONTROLLER', 'VIEWER'] as const
export type SchoolRole = 'GLOBAL_ADMIN' | typeof staffRoles[number]
export type Role = 'ROOT' | SchoolRole
export const roleLabel = (role: string) => role.split('_').map((part) => part[0] + part.slice(1).toLowerCase()).join(' ')
const read: Record<string, string[]> = {
 CLASS_TEACHER: ['student_profile', 'student_academics', 'events', 'dashboard', 'sessions', 'classes', 'subjects', 'students', 'attendance', 'timetable'],
 OFFICE_CLERK: ['events', 'dashboard', 'sessions', 'classes', 'subjects', 'students', 'student_profile', 'teachers', 'teacher_profile', 'admissions', 'documents'],
 FEE_COLLECTOR: ['students', 'student_profile', 'events', 'dashboard', 'sessions', 'classes', 'fees', 'fee_structures', 'fee_collection'],
 ACADEMIC_CONTROLLER: ['session_management', 'events', 'dashboard', 'sessions', 'classes', 'subjects', 'students', 'student_profile', 'student_academics', 'teachers', 'teacher_profile', 'attendance', 'timetable', 'promotion', 'documents'],
 VIEWER: ['dashboard', 'sessions', 'classes', 'subjects', 'students', 'student_profile', 'student_academics', 'teachers', 'teacher_profile', 'admissions', 'attendance', 'timetable', 'events', 'fees', 'fee_structures', 'fee_collection', 'documents'],
}
const write: Record<string, string[]> = { CLASS_TEACHER: ['attendance'], OFFICE_CLERK: ['admissions', 'student_profile', 'teacher_profile'], FEE_COLLECTOR: ['fee_collection'], ACADEMIC_CONTROLLER: ['session_management', 'events', 'sessions', 'classes', 'subjects', 'timetable', 'promotion', 'student_academics'], VIEWER: [] }
export function can(role: string | undefined, resource: string, editing = false) { if (resource === 'student_results') resource = 'student_academics'; return !!role && (role === 'GLOBAL_ADMIN' || (editing ? write : read)[role]?.includes(resource) === true) }
export function usePermissions() { const { user } = useAuth(); const { school } = useTheme(); const role = user?.role; const examsEnabled = school?.module_codes?.includes('EXAMS') ?? false; const canRead = useCallback((resource: string) => can(role, resource), [role]); const canWrite = useCallback((resource: string) => can(role, resource, true) && (role !== 'ACADEMIC_CONTROLLER' || resource !== 'student_results' || examsEnabled), [role, examsEnabled]); return { role, canRead, canWrite } }
export function pageResource(path: string) {
 if (path === '/certificates'||path === '/documents') return 'documents'
 if (path === '/audit-logs' || path === '/data-explorer') return 'admin_tools'
 if (path === '/sessions') return 'session_management'
 if (path.startsWith('/sessions/rollover')) return 'promotion'
 if (path.startsWith('/fees/structures')) return 'fee_structures'
 if (/^\/students\/[^/]+/.test(path)) return 'student_profile'
 return ({ sections: 'classes', profile: 'self' } as Record<string, string>)[path.split('/')[1]] ?? path.split('/')[1]
}

export function canGenerateDocument(role:string|undefined,recipientType:string,type:string){
 if(role==='GLOBAL_ADMIN')return true
 if(recipientType!=='STUDENT')return false
 return role==='OFFICE_CLERK'&&['ID_CARD','BONAFIDE'].includes(type)||role==='ACADEMIC_CONTROLLER'&&type==='REPORT_CARD'
}
