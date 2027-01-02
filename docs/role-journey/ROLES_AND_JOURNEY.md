# Roles & End-to-End User Journey

## 1. Current Basic roles

There are exactly six school roles in Basic. Root (`ROOT`, no school ID) is a separate platform role that logs in at `/root/login`, creates schools/invites the initial Global Admin, controls bundles/themes and manages tenant lifecycle.

| School role | Write access | Read access |
| --- | --- | --- |
| `GLOBAL_ADMIN` | Entire school, Settings/theme, creation/editing/deactivation/assignment of the five staff roles | All school modules |
| `CLASS_TEACHER` | Student and teacher attendance; assessment marks; student report cards only | Dashboard, Classes/Sections, Subjects, Timetable, teacher profiles, student information/history/results/fees, fee structures and Events |
| `OFFICE_CLERK` | Admissions and final enrollment; permanent student/teacher profiles; document issuance | Dashboard, Classes/Sections, Subjects, Admissions, student/teacher information, Fees register/student fee history, fee structures, Events and document history |
| `FEE_COLLECTOR` | Fee collection/payments; saved receipts and student No Dues issuance | Dashboard, Classes/Sections, student information/placement, fee structures, fee history and Events; no assessment results |
| `ACADEMIC_CONTROLLER` | Sessions, Classes/Sections/subjects, teacher teaching assignments, Timetable, Promotion/Rollover, marks, fee structures, Events/Holidays and documents | Dashboard, Teachers, student information/history/results/fees and Attendance |
| `VIEWER` | None | All Basic modules except Settings/user management and Promotion/Rollover |

All roles use `/login` with school code, email and password, the same shell and the normal environment-dependent MFA flow. Basic staff access does not enable the broader Growth student/parent/teacher portals. Teacher records are distinct from login accounts.

Global Admin opens Settings -> Users to manage the five fixed staff accounts. Basic permits **one user per staff role**, including inactive accounts. The UI displays 0/1 or 1/1 and disables occupied Create slots. Roles are fixed after account creation; changing a role returns 409 `ROLE_IMMUTABLE`. Creation and account-update APIs enforce the slot limit transactionally and return `409` with `detail.code = ROLE_LIMIT_REACHED`. Deactivated accounts retain their slots; edit or reactivate them; roles cannot be reassigned. Only Global Admin can use these management endpoints. They do not allow assignment of Root, Global Admin, custom roles or arbitrary permissions, or editing an existing administrator account.

Class Teachers cannot access Admissions, Promotion, Settings or fee collection; report cards are their only issuable documents. Office Clerks can read the Fees register, fee history/receipts and structures, but cannot collect payments, change structures, or access Attendance, Timetable, Promotion, marks or Settings. Authorized saved documents remain available. Fee Collectors cannot change structures or access Admissions, Teachers, Attendance, Subjects, Timetable, Promotion, Settings or assessment results. Academic Controllers cannot access Admissions, Settings, personal teacher editing or fee collection. Academic setup includes section-specific teaching assignment editing through a dedicated endpoint. Viewer has no school mutations. Settings and staff account management remain Global Admin only. All roles can read session lookups, but only Global Admin and Academic Controller see Sessions/Promotion navigation. Personal account identity stays admin-managed; each user can maintain their own password/MFA.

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

- Class Teacher reads student Overview (Aadhaar masked), Academic History, Assessment Results and Fees; issues student Report Cards only, without profile or fee mutations.
- Fee Collector reads Students, Overview and Academic History plus fee history/collection. Assessment results remain hidden; authorized saved receipts and student No Dues documents are available.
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

Documents & Certificates (`/certificates`) uses one frozen certificate history for both recipient profiles and central issue/reprint. Global Admin, Office Clerk and Academic Controller issue supported student/teacher documents. Class Teacher issues student report cards only; Fee Collector issues student No Dues and views automatically saved payment receipts. Fee Collector cannot access teacher documents; Class Teacher sees report cards only. Viewer can View/Print but cannot issue. ID cards support single preview and bulk A4 sheets for students or teachers with multiple class/section filters. A recipient can be searched by name or human ID. Every reprint uses the original saved snapshot, including school logo and theme; no PDF blobs are stored.

Root can confirm deletion of filtered audit logs across schools; Global Admin can delete only their own school's filtered logs. Every deletion retains a compact deletion audit entry. Read-only detail modals have no Edit/Delete actions; actions remain on table rows. Modal opening freezes background page scrolling.


Student Documents retains three action cards: Student ID card, Report card and Bonafide certificate. Generate opens a compact tailored modal. ID confirms session/class-section/roll; Report requires a recorded assessment; Bonafide has optional purpose and issue_date defaulting to today. Generated history shows Details / Purpose, Issued by and View / Print. Issuer name, effective issue date and document details come from the immutable snapshot. Print renders that saved snapshot directly, including after promotion. Teacher documents and student TC follow the current type-level document permission matrix. Every legacy and central generation endpoint enforces the same type-level role matrix.


ID card issuance (single or class/section bulk A4) is limited to Global Admin, Office Clerk and Academic Controller. Viewer can view/print saved cards without issuing. Bulk issuance is atomic and idempotent. Teacher Experience and Relieving letters are available to Global Admin, Office Clerk and Academic Controller; Relieving requires the last working date. All document history supports inline Session filtering, searchable Details/Purpose and icon-only View/Print. School profile/code/contact/logo changes in Settings remain Global Admin-only and never alter saved certificate snapshots. Report card generation permits Global Admin, Academic Controller, Office Clerk and Class Teacher; grade bands are shared with Assessment Results.


No Dues certificates follow type-level permissions (student: Global Admin, Office Clerk, Academic Controller, Fee Collector; teacher: Global Admin, Office Clerk, Academic Controller): student fees must be configured and clear across all sessions; teacher clearance is explicitly confirmed by the administrator. Issue document is available within Student/Teacher Documents according to existing type permissions. Fee payment proofs are generated atomically into certificate history, preserving month/component breakdowns and discounts. Global Admin/Viewer may read these financial documents; Office Clerk/Academic Controller have read-only financial receipt list/detail access. Fee Collector keeps existing Fees receipt access. Global Admin and Fee Collector may record an explained discount while collecting; discounts reduce dues without counting as cash. Settings logo/cover removal requires confirmation before saving. Public school login branding exposes only theme colors and a saved cover, with a themed fallback.


Student No Dues with pending balances now opens a fee-review modal for the administrator, grouped by session with unpaid months/components and a non-duplicated total. There is no expected error toast. Issue document -> Fee receipt lets Global Admin select/view/print existing payment proofs without creating new ones. Existing read-only and finance permissions remain unchanged. Login appearance remembers only the last public school code/colors/cover in a cookie plus browser cache; authentication inputs, authorization and MFA are unchanged. Uploaded logo/cover data remains in the school's database settings.


## Operational refinements (January 2027)

- New-school Global Admin dashboards show **Update school details** above incomplete setup progress. Academic Controllers see academic setup progress until session/classes/subjects exist. Quick links occupy a full-width row. Calendars include session starts and school events, never synthetic session-end items.
- Admissions captures student Aadhaar, both parent names, father Aadhaar and optional mother Aadhaar, DOB/gender, address, blood group, emergency contacts and repeatable previous schools. Approval/final enrollment preserves the complete profile. Teacher forms similarly preserve identity, blood group, contact/employment details and repeatable experience; saved values appear in their overview.
- Teaching eligibility is class-section specific (`5 A` and `5 B` are separate scopes). Subject qualifications and exact scopes are enforced during timetable generation, available-teacher suggestions, edits and swaps. Existing eligibility is backfilled to existing sections by migration `20270102_0022`. Newly added sections require explicit eligibility.
- Class creation offers subjects for each class row with **Select all**; subjects remain shared by all sections of that class/session. Class details offer quick class-teacher/monitor assignment. Changing class teacher updates first-period lessons only when the replacement is qualified and available; conflicting changes return 409.
- Attendance corrections require a reason of at least three characters. Both registers show the reason field in the confirmation modal, and the backend persists it on corrected rows and includes it in audit summaries. Initial marking does not require a reason. Teachers can mark student and school teacher attendance.
- Fee structure creation selects session/class once, then adds component rows. `POST /school/fees/components/batch` validates and commits all rows atomically; duplicate names or a second monthly component reject the entire batch. Office and Fee Collector have read-only structure access. Office profile responses omit marks but include assessment names for report-card issuance; saved report documents remain available through the authorized document flow.
- School settings separates **School details**, **Theme & appearance** and **Users**. Board type and affiliation appear below the school name in navigation. Shared branding includes uploaded logos for every role; private Settings APIs remain blocked.


## Assessment entry, private uploads and account setup

- Assessment entry loads only subjects assigned to the selected enrollment class/session. Pick an assessment once, then enter maximum/obtained marks and optional preset/custom remarks for every subject. The batch API validates the complete set and commits atomically. No global subject picker is used.
- Mother Aadhaar is optional; if supplied, exactly 12 digits are required. Student/father Aadhaar, parent names and emergency-contact requirements remain enforced at final enrollment.
- Office may select subject qualifications while creating a teacher. Editing existing teaching eligibility remains Global Admin/Academic Controller work; class-section eligibility rules are unchanged.
- Private uploaded documents are separate from generated certificate snapshots. Global Admin, Office Clerk and Academic Controller can upload/list/download/delete same-school Student/Teacher attachments. Other roles, including Root, cannot access attachment APIs. Generated-document permissions are still checked separately by document type.
- Password/MFA setup is enforced by backend dependencies and frontend setup routes. First-password setup reuses the authenticated temporary-password session. Password changes/resets and deactivation increment a session version; logout revokes the specific session in Redis. MFA reset invalidates previous sessions. Non-development MFA skipping is forbidden.
- The shared header shows the role beside the page title, with only the user's name beside the profile circle. Mobile/tablet use a dismissible navigation drawer; tables scroll within their own regions.


### New API contracts

- `GET /api/v1/school/students/{student_id}/results/entry?enrollment_id=...` returns `subjects: [{id, name, code}]` for that enrollment's class/session.
- `POST /api/v1/school/students/{student_id}/results/batch` accepts `enrollment_id`, `assessment_name` and `results: [{subject_id, maximum_marks, marks_obtained, remarks}]`; returns `{saved: count}`. Duplicate/unassigned/missing subjects and marks exceeding the maximum return 422. Results module read/write permissions apply respectively.
- `GET /api/v1/school/uploaded-documents?recipient_type=STUDENT|TEACHER&recipient_id=...` lists private metadata. `POST` on the same path accepts multipart recipient type/ID, title, document_type and file. Categories: IDENTITY_PROOF, PREVIOUS_SCHOOL, MEDICAL, QUALIFICATION, OTHER. `GET /{document_id}/file` downloads; `DELETE /{document_id}` removes after frontend confirmation. No public storage key is returned.
- `uploaded_documents` stores school/recipient FKs, title/category, original filename, generated private storage key, MIME, byte count and uploader identity/time. The file itself stays in private filesystem storage. Uploads are capped at 2 MB/file (including when an older environment requests a higher limit); the default quota is 500 MB/school.
- `POST /api/v1/profile/password/initial` accepts only `new_password` for a pending first-password account. `users.session_version` and JWT `sv` invalidate prior sessions after password/activity changes. `/auth/me` exposes `must_set_password` and `mfa_setup_required` for setup routing.


## Existing-school onboarding: Data Migration

Global Admin alone opens System -> Data Migration (`/data-migration`). Root and every staff role are blocked in navigation, direct routes and `/api/v1/migration/*` APIs. Choose an active/upcoming school session, download the four-sheet template, upload one workbook or individual entity files, validate, then confirm one atomic import. Optional Skip invalid rows remains explicit and respects dependency errors.

Import reuses existing setup but never overwrites existing people or subject identities. It creates Active enrollments directly without admission applications, preserves legacy IDs, and records collectable opening dues on the enrollment. Teacher subject qualifications import without automatically granting class/section teaching eligibility. New normal admissions retain mandatory identity fields; incomplete legacy profiles can be completed later. One aggregate audit event records each batch. See [Data Migration](../phases/phase-1/DATA_MIGRATION.md) for schemas, mappings, limits and endpoints.
