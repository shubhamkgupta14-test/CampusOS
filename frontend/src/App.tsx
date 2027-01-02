import { DataMigrationPage } from './modules/migration/DataMigrationPage'
import { PasswordSetupPage } from './modules/auth/PasswordSetupPage'
import { CertificatesPage } from './modules/certificates/CertificatesPanel'
import { AuditPage } from './modules/audit/AuditPage'
import { DataExplorerPage } from './modules/data_explorer/DataExplorerPage'
import { EventsPage } from './modules/events/EventsPage'
import { TeacherProfilePage } from './modules/users/TeacherProfilePage'
import { StudentProfilePage } from './modules/admissions/StudentProfilePage'
import { TimetablePage } from './modules/timetable/TimetablePage'
import { FeeRegisterPage } from './modules/fees/FeeRegisterPage'
import { FeeStructuresPage } from './modules/fees/FeeStructuresPage'
import { PromotionPage } from './modules/core_setup/PromotionPage'
import { Navigate, Route, Routes } from 'react-router-dom'
import { ProtectedRoute } from './core/AuthContext'
import { AppShell } from './core/AppShell'
import { AdmissionsPage } from './modules/admissions/AdmissionsPage'
import { StudentsPage } from './modules/admissions/StudentsPage'
import { RootLoginPage, SchoolLoginPage } from './modules/auth/LoginPages'
import { DashboardPage } from './modules/core_setup/DashboardPage'
import { SetupResourcePage } from './modules/core_setup/SetupResourcePage'
import { RowSetupPage } from './modules/core_setup/RowSetupPage'
import { RootDashboard } from './modules/root/RootDashboard'
import { SchoolLifecyclePage } from './modules/root/SchoolLifecyclePage'
import { SchoolsPage } from './modules/root/SchoolsPage'
import { SettingsPage } from './modules/school_settings/SettingsPage'
import { TeachersPage } from './modules/users/TeachersPage'
import { ProfilePage } from './modules/profile/ProfilePage'
import { ToastHost } from './core/Toast'
import { MfaSetupPage } from './modules/auth/MfaSetupPage'
import { AttendancePage } from './modules/attendance/AttendancePage'
import { InvitationPage } from './modules/auth/InvitationPage'

export default function App() {
  return <><ToastHost /><Routes><Route path="/setup/password" element={<PasswordSetupPage/>}/><Route path="/login" element={<SchoolLoginPage />} /><Route path="/invite/:token" element={<InvitationPage />} /><Route path="/root/login" element={<RootLoginPage />} /><Route path="/setup/mfa" element={<MfaSetupPage />} /><Route element={<ProtectedRoute role="ROOT"><AppShell root /></ProtectedRoute>}><Route path="/root/audit-logs" element={<AuditPage />} /><Route path="/root/dashboard" element={<RootDashboard />} /><Route path="/root/schools" element={<SchoolsPage />} /><Route path="/root/schools/manage" element={<SchoolLifecyclePage />} /><Route path="/root/profile" element={<ProfilePage />} /></Route><Route element={<ProtectedRoute role="GLOBAL_ADMIN"><AppShell /></ProtectedRoute>}><Route path="/certificates" element={<CertificatesPage/>}/><Route path="/documents" element={<Navigate to="/certificates" replace/>}/><Route path="/events" element={<EventsPage />} /><Route path="/audit-logs" element={<AuditPage />} /><Route path="/data-migration" element={<DataMigrationPage/>}/><Route path="/data-explorer" element={<DataExplorerPage />} /><Route path="/dashboard" element={<DashboardPage />} /><Route path="/fees" element={<FeeRegisterPage />} /><Route path="/fees/structures" element={<FeeStructuresPage />} /><Route path="/attendance" element={<AttendancePage />} /><Route path="/sessions/rollover" element={<PromotionPage />} /><Route path="/sessions" element={<SetupResourcePage resource="sessions" />} /><Route path="/classes" element={<RowSetupPage resource="classes" />} /><Route path="/sections" element={<SetupResourcePage resource="sections" />} /><Route path="/subjects" element={<RowSetupPage resource="subjects" />} /><Route path="/teachers" element={<TeachersPage />} /><Route path="/teachers/:teacherId" element={<TeacherProfilePage />} /><Route path="/admissions" element={<AdmissionsPage />} /><Route path="/students" element={<StudentsPage />} /><Route path="/students/:studentId" element={<StudentProfilePage />} /><Route path="/timetable" element={<TimetablePage />} /><Route path="/settings" element={<SettingsPage />} /><Route path="/profile" element={<ProfilePage />} /></Route><Route path="*" element={<Navigate to="/login" replace />} /></Routes></>
}






