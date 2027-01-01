# Roles & End-to-End User Journey

## 1. Current Basic roles

There are exactly six school roles in Basic. Root (`ROOT`, no school ID) is a separate platform role that logs in at `/root/login`, creates schools/invites the initial Global Admin, controls bundles/themes and manages tenant lifecycle.

| School role | Write access | Read access |
| --- | --- | --- |
| `GLOBAL_ADMIN` | Entire school, Settings/theme, creation/editing/deactivation/assignment of the five staff roles | All school modules |
| `CLASS_TEACHER` | Attendance mark/update only | Dashboard, Sessions, Classes/Sections, Subjects, student information/academic history/results, Attendance, Timetable, Events |
| `OFFICE_CLERK` | Admissions; permanent student and teacher information; student ID/Bonafide generation | Dashboard, Sessions, Classes/Sections, Subjects, Admissions, student/teacher information and document history |
| `FEE_COLLECTOR` | Fee collection/payments/receipts only | Dashboard, Sessions, Classes/Sections, fee structures, Fee Register, Students information and academic placement history, Events |
| `ACADEMIC_CONTROLLER` | Events/Holidays, Sessions, Classes/Sections, Subjects, Timetable, Promotion/Rollover, academic remarks and Exams/Marks when enabled; student report-card generation | Dashboard, Teachers, Students, Attendance and academic records |
| `VIEWER` | None | All Basic modules except Settings/user management and Promotion/Rollover |

All roles use `/login` with school code, email and password, the same shell and the normal environment-dependent MFA flow. Basic staff access does not enable the broader Growth student/parent/teacher portals. Teacher records are distinct from login accounts.

Global Admin opens Settings -> Users to manage the five fixed staff accounts. Basic permits **one user per staff role**, including inactive accounts. The UI displays 0/1 or 1/1 and disables occupied Create slots. Roles are fixed after account creation; changing a role returns 409 `ROLE_IMMUTABLE`. Creation and account-update APIs enforce the slot limit transactionally and return `409` with `detail.code = ROLE_LIMIT_REACHED`. Deactivated accounts retain their slots; edit or reactivate them; roles cannot be reassigned. Only Global Admin can use these management endpoints. They do not allow assignment of Root, Global Admin, custom roles or arbitrary permissions, or editing an existing administrator account.

Class Teachers cannot access Fees, Admissions, Teachers, Promotion or Settings. Office Clerks cannot access Fees, Attendance, Timetable, Promotion or Settings. Fee Collectors cannot edit fee structures or access Admissions, Teachers, Attendance, Timetable, Subjects, Promotion, Settings or assessment results. Academic Controllers cannot access Fees, Admissions or Settings. Viewer has no school mutation controls or write APIs. Personal account identity is admin-managed; each user can maintain their own password/MFA without access to other users or role assignment.

All school routes check permissions in FastAPI dependencies and retain tenant scoping. Unauthorized modules/writes return 403. Current role membership and deactivation are checked against current database state on every request. Staff branding comes from a separate read-only endpoint; Settings stays blocked and hidden. See [Basic RBAC](../phases/phase-1/BASIC_RBAC.md) for exact endpoints, boundary rules and verification.

### Dashboards

- Global Admin / Viewer: full school overview, students/teachers, active session, attendance and fee totals. During incomplete setup show only summary widgets and progress; after completion show analytics and hide progress.
- Class Teacher: today's attendance/unmarked summary, class/section quick-mark shortcuts and recent absent records.
- Office Clerk: pending enrollment requests, recent admissions, Enroll student and View Students.
- Fee Collector: today's collection, session collected/due and Collect Fees.
- Academic Controller: active session and class/section/subject counts, timetable and rollover shortcuts.

### Future roles

Growth portals and future roles (Student, Parent, Principal, IT Admin, Registrar, Accountant, HR) and add-on operators (Librarian, Transport Manager, Hostel Warden, Clinic Nurse, Store Manager) remain outside this Basic role catalog. They cannot inherit Global Admin permissions through a custom role.

## 2. End-to-End User Journey (Phase 1 Scope)

Global Admin sees a school overview with incomplete setup guidance, monthly/annual fees, today's attendance, academic dates and recorded top results. Common filters apply immediately on the page. More filters stays staged until Apply; sorting is on table headers. See [dashboard and list controls](../phases/phase-1/DASHBOARD_AND_LIST_CONTROLS.md).

The office extension adds three-step admissions, a full student record page (Overview, Documents, Academic History, Fees, Assessment Results), same-school sibling matching and session/assessment results. Administrators generate and reprint student ID cards, report cards and bonafide certificates. School-wide timetables support lunch, daily/weekly patterns, a teacher assignment table, validated teacher swaps, cell edits and printing. Teacher records open an individual page with employment history, teaching-class eligibility, day-wise schedule and generated documents. Student history supports multiple previous schools with years. See [teacher profiles and timetable swaps](../phases/phase-1/TEACHER_PROFILES_AND_TIMETABLE_SWAPS.md). See [student profiles and timetable](../phases/phase-1/STUDENT_PROFILES_AND_TIMETABLE.md) for endpoints, validation and scope.
```text
[1] ROOT (/root/login)
     └─▶ Create School Tenant (generates school_code)
           ├─▶ Pick Theme Preset (with live preview)
           ├─▶ Pick Bundle (Basic / Growth / Full) + optional Add-Ons
           └─▶ Invite School's Initial Global Admin
           *(Root can also Disable or Delete any school on the School Lifecycle page)*
                 │
                 ▼
[2] GLOBAL ADMIN (/login with school_code + email + password)
     └─▶ Mandatory Setup Checklist:
           1. Create Academic Session (e.g., 2026-27) & mark ACTIVE
           2. Create Classes & Sections (e.g., Grade 10 - A, B)
           3. Create Subjects (e.g., Mathematics, Science, English)
     └─▶ Add Teachers (record only in Phase 1; assign Class Teacher to Class/Section)
     └─▶ Admit Students (record only in Phase 1; assign Session, Class, Section, Roll No.)
     └─▶ [Build Step 2] Office marks Attendance and manages enrollment/session rollover
     └─▶ [Build Step 3] Office configures fees, collects tuition/Other fees, and prints receipts via Fees
     └─▶ [Later build] Certificates and notices
```

## Staff access refinements and calendar

- Class Teacher reads student Overview (Aadhaar masked), Academic History and Assessment Results; no fees, documents or profile mutations.
- Fee Collector reads Students, Overview and Academic History plus fee history/collection. Assessment results and documents remain hidden.
- Viewer reads saved student/teacher documents and fee structures from Fees and Admissions; Promotion/Rollover is hidden and forbidden.
- All staff can read Events & Holidays. Global Admin and Academic Controller create, edit and delete school calendar entries. Holidays close attendance; ordinary events highlight attendance dates without closing them.
- Aadhaar is masked in API responses for roles other than Global Admin and Office Clerk. These read-only roles never receive an unmask control. Teacher Aadhaar is optional and validates exactly 12 digits when provided.
- Staff roles remain immutable after creation. Sessions remain readable for context; Promotion/Rollover is limited to Global Admin and Academic Controller.

## Administrator tools and teacher attendance

Global Admin alone uses Global Search & Data Explorer to search twelve allowlisted school tables and make confirmed, validated quick edits. Root has no access to this operational editor. Root reads all-school Audit Logs with a School filter; Global Admin reads their own school's logs; staff cannot access audit logs. See [administrator tools and attendance](../phases/phase-1/ADMIN_TOOLS_AND_TEACHER_ATTENDANCE.md).

Only Global Admin and Academic Controller see Sessions management. Other roles retain the session lookups required by their module filters. The grouped navigation follows Overview; Academic Setup (Sessions, Classes, Subjects, Timetable); People & Admissions (Admissions, Students, Teachers, Promotion/Rollover); Daily Operations (Attendance, Events & Holidays); Finance (Fees); and Global Admin System tools (Settings, Data Explorer, Audit Logs). Student profiles offer monthly Attendance history for roles that can read Attendance. Teacher self-attendance requires an exact login-email link and is limited to today; Global Admin can mark the full teacher register. Teacher Aadhaar follows the same reveal permissions as student Aadhaar.

Every school-role dashboard includes the shared read-only event calendar with its own school events, holidays and session dates. Event management remains restricted to Global Admin and Academic Controller. Global Admin/Viewer retain the existing setup-progress rule: the calendar appears after setup completes.

Data-dependent screens use page-specific skeleton compositions inside the persistent shell. Dashboard detail cards and calendars share a two-column row on larger screens. Changes to a page layout must include its skeleton update; see the Skeleton Loading System in DESIGN_SYSTEM.md.

Audit detail access follows the same read-only ROOT / own-school GLOBAL_ADMIN boundary as audit lists. Changed values are allowlisted business fields with related display names; credentials, Aadhaar and raw profile data are excluded. Class and subject overview endpoints retain existing Classes/Subjects read permissions and expose public labels only. Promotion review and commit operate only on selected roster rows.


Current admissions journey: Enroll (`PENDING`) -> Approve (`APPROVED`) -> Final Enrollment (`FINAL_ENROLLED`), with Reject (`REJECTED`) before finalization. The compact final step captures academic placement only; no repeated personal-details step. Global Admin and Office Clerk operate admissions. Rejected and finally enrolled requests remain locked.

Documents & Certificates (`/certificates`) is the shared document issue/history page. Global Admin issues all supported documents. Office Clerk generates student ID cards and Bonafide certificates; Academic Controller generates student report cards. Viewer retains read-only View/Print access; Class Teacher, Fee Collector and Root cannot use its APIs. Student/teacher profiles show the same certificate history and frozen previews. Bonafide, service, ID, TC and assessment report documents share one immutable certificate store. Theme, school metadata and recipient details are frozen when issued, so future edits do not alter reprints. No PDF blobs are stored; Print / Save PDF renders the saved snapshot on demand. Settings allows the school address and affiliation number used on documents.

Root can confirm deletion of filtered audit logs across schools; Global Admin can delete only their own school's filtered logs. Every deletion retains a compact deletion audit entry. Read-only detail modals have no Edit/Delete actions; actions remain on table rows. Modal opening freezes background page scrolling.


Student Documents retains three action cards: Student ID card, Report card and Bonafide certificate. Generate opens a compact tailored modal. ID confirms session/class-section/roll; Report requires a recorded assessment; Bonafide has optional purpose and issue_date defaulting to today. Generated history shows Details / Purpose, Issued by and View / Print. Issuer name, effective issue date and document details come from the immutable snapshot. Print renders that saved snapshot directly, including after promotion. Teacher documents and student TC remain Global Admin issuance only. Every legacy and central generation endpoint enforces the same type-level role matrix.


ID card issuance (single or class/section bulk A4) is limited to Global Admin and Office Clerk. Viewer can view/print saved cards without issuing. Bulk issuance is atomic and idempotent. Teacher Experience and Relieving letters remain Global Admin-only; Relieving requires the last working date. All document history supports inline Session filtering, searchable Details/Purpose and icon-only View/Print. School profile/code/contact/logo changes in Settings remain Global Admin-only and never alter saved certificate snapshots. Report card generation remains Global Admin/Academic Controller; grade bands are shared with Assessment Results.


No Dues certificates are Global Admin-only: student fees must be configured and clear across all sessions; teacher clearance is explicitly confirmed by the administrator. Issue document is available within Student/Teacher Documents according to existing type permissions. Fee payment proofs are generated atomically into certificate history, preserving month/component breakdowns and discounts. Global Admin/Viewer may read these financial documents; Office Clerk/Academic Controller are denied financial receipt list/detail access. Fee Collector keeps existing Fees receipt access. Global Admin and Fee Collector may record an explained discount while collecting; discounts reduce dues without counting as cash. Settings logo/cover removal requires confirmation before saving. Public school login branding exposes only theme colors and a saved cover, with a themed fallback.


Student No Dues with pending balances now opens a fee-review modal for the administrator, grouped by session with unpaid months/components and a non-duplicated total. There is no expected error toast. Issue document -> Fee receipt lets Global Admin select/view/print existing payment proofs without creating new ones. Existing read-only and finance permissions remain unchanged. Login appearance remembers only the last public school code/colors/cover in a cookie plus browser cache; authentication inputs, authorization and MFA are unchanged. Uploaded logo/cover data remains in the school's database settings.
