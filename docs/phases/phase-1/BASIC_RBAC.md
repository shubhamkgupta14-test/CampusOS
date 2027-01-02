# Basic role-based access

Applies to `bundle_code == 'BASIC'`. Root is a separate platform role. School staff use the existing `/login`, cookie/token authentication, environment rules and MFA flow. Teacher records and staff login accounts are separate entities.

## Fixed roles

| Role | Write | Read |
| --- | --- | --- |
| GLOBAL_ADMIN | All school operations, Settings/theme and staff accounts | All school modules |
| CLASS_TEACHER | Student/teacher attendance, student marks, report cards only | Academic structure, Timetable, teacher profiles, student information/history/results/fees, fee structures, Events |
| OFFICE_CLERK | Admissions/final enrollment, student/teacher information, document issuance | Academic structure, Admissions, student/teacher profiles, fee structures, Events and saved documents |
| FEE_COLLECTOR | Fee collection, payments/receipts, student No Dues | Student information/placement and fees, fee structures, Events |
| ACADEMIC_CONTROLLER | Academic setup, section-specific teaching assignments, Timetable, Promotion, marks, fee structures, Events/Holidays and document issuance | Teachers, students/results/fees and Attendance |
| VIEWER | None | Every Basic module except Settings and user management |

All unspecified access is denied. No custom roles, permission grants or Global Admin assignments exist in the staff management API. The existing Root school-creation/invitation flow remains the way to establish the school administrator.

Office clerks update permanent student information through `PATCH /school/students/{id}/profile`; they cannot delete students, change existing placement through the legacy student PUT endpoint, modify marks or perform rollover. Admissions enrollment still creates placement atomically. Office Clerk information edits cannot change employee IDs or teaching assignments. Academic Controllers use `PUT /school/teachers/{id}/assignments` for subject qualifications, exact class-section eligibility and class-teacher assignments, without personal profile mutation. New teacher information records may be created without teaching assignments.

Viewer and other read-only users can view existing document snapshots/receipts, but cannot generate new documents, edit fee structures or collect payments. Fee preview POST requires collection permission even though it does not persist a payment. Personal account information is managed by Global Admin; each user retains access to their own password/MFA security maintenance. Those self-service security endpoints cannot assign roles or target other users.

## Enforcement

- Every school feature route uses the `SchoolAccess` FastAPI dependency. It maps the actual path/method to the fixed permission matrix; unknown scopes fail closed. Settings/theme and account management retain explicit Global Admin dependencies.
- Authentication checks active user, current database role membership, active school and Basic eligibility for staff roles on every request. Deactivation invalidates access immediately; role membership is checked on every request, and the management API cannot change an existing role. MFA challenges also recheck account/role/school state.
- All records and queries retain school scoping. A role never changes the tenant used by a query.
- All permitted student profile views mask Aadhaar outside Global Admin/Office Clerk. Fee Collectors see information and placement with fee history; assessment results are omitted for Fee Collectors and Office Clerks. Clerk teacher profiles omit timetable lessons.
- Academic Controllers and Class Teachers can maintain Basic student assessment results; no EXAMS add-on is required for these Basic profile/result workflows.
- Staff cannot read any `/school/settings` or theme management endpoints. `GET /school/branding` supplies only name/code/theme/logo and enabled module codes for the shared shell.

## Settings -> Users

Migration `20261228_0016` inserts the five fixed staff roles. It does not create accounts or alter school data. The base seed also maintains the role catalog.

Endpoints under `/api/v1`, Global Admin only:

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/users` | Staff accounts and per-role slots (`used`, `limit`) |
| POST | `/users` | Create one staff account with full name, email, fixed role and temporary password |
| PUT | `/users/{id}` | Change name/email/activity or optionally set a new temporary password; role must match the original role |

Account payloads reject extra fields. Passwords are hashed and are never returned. Global Admin/Root accounts cannot be changed through these staff endpoints, including by another Global Admin. Foreign-school account IDs return 404.

New staff passwords prefill only when both frontend and backend confirm development and enable the dev-prefill flags. Optional password resets stay blank in every environment. Logout cancels obsolete private requests and clears local authentication before waiting for the cookie response. See [development prefill and logout](AUTH_SESSION_BEHAVIOR.md).

Basic allows at most one account per non-admin role, including inactive accounts. Creation and account updates acquire the same school-row transaction lock before checking occupancy; updates must retain the original role. Concurrent requests cannot claim the same role. A conflict returns HTTP 409 with `detail.code = ROLE_LIMIT_REACHED` and a readable `detail.message`. A forbidden role assignment returns 403.

The Users tab shows five slot cards with 0/1 or 1/1 and disables Create for occupied roles. Role selection is available only during creation. Existing accounts can update identity, activity and temporary passwords; their role is read-only. Attempting to change an existing staff role returns 409 with `detail.code = ROLE_IMMUTABLE`, even if the destination slot is empty. Invalid administrator/custom roles remain forbidden (403).

## Shared shell and dashboards

Navigation and direct page entry use the permission map. Read-only pages omit create/edit/delete controls in tables, detail modals, profile tabs and forms. Read-only fee history omits payment inputs. Attendance readers see recorded statuses instead of editable pills.

- Global Admin/Viewer: school overview, active session, students, teachers, attendance and fee totals. Existing incomplete-setup behavior remains: summary widgets and progress only until setup completes.
- Class Teacher: today's recorded/unmarked attendance, last-seven-day absent-record count and class/section quick-mark links.
- Office Clerk: enquiry/application/approved counts, recent admissions and New Enquiry / View Students links.
- Fee Collector: today's collected amount, session collected/due and a Collect Fees modal shortcut.
- Academic Controller: active session and class/section/subject counts with timetable/rollover links.

Staff dashboard responses omit unauthorized module details; hiding a widget is not the security boundary.

## Apply and test

From `backend`:

```powershell
python -m alembic upgrade head
python -m pytest -q
python -m scripts.verify_basic_rbac
python -m ruff check app tests scripts
```

The verifier creates isolated schools, exercises all six roles against real PostgreSQL/API routes, and removes the schools afterwards. It covers permitted reads and writes, forbidden routes, shared login, concurrent creation and rejected role-change slot claims, inactive slots, immutable roles, stale tokens, deactivation, escalation attempts, Exams gating, scoped dashboards and tenant isolation. Existing school data is not reseeded.

From `frontend`: `npm test`, `npm run build`, `npm run lint`. Role tests cover all six sidebars/dashboards, direct Settings denial, read-only actions, fee history, staff slots and the absence of Global Admin from assignable roles.

## Current staff access refinements

Class Teacher can read student profiles and assessment results; Fee Collector can read the student roster, profile information and academic placement history in addition to fees. Class Teachers can also maintain student marks and issue report cards; Fee Collectors can issue cleared student No Dues and view saved receipts. Read-only staff receive masked Aadhaar in profile API responses. Viewer can read documents and fee structures, but cannot access promotion. All school staff read events; only Global Admin/Academic Controller manage events and holidays. These refinements supersede older roster/profile restrictions above. See ROLES_AND_JOURNEY.md for the current matrix.


## Operational API boundaries

- `POST /school/fees/components/batch`: Global Admin / Academic Controller only; session/class once and up to 50 components, one transaction, existing structure locks apply.
- `PUT /school/teachers/{id}/assignments`: Global Admin / Academic Controller; only subject IDs, eligible class-section scopes and class-teacher assignment fields. Foreign class/section/subject IDs are rejected.
- `PUT /school/setup/classes/{id}/quick-assignment`: Global Admin / Academic Controller; validates active-session monitor placement and class-teacher qualification/availability, preserving timetable first-period rules.
- Student and teacher attendance saves require `reason` when an existing status changes. Reasons are persisted and audited; initial marks need no reason. Class Teacher can mark the school teacher roster.
- `POST /school/certificates/bulk-id-cards`: Global Admin / Academic Controller / Office Clerk. `recipient_type` selects students/teachers; `class_ids` and `section_ids` are multi-select filters. Saved snapshot generation is atomic and request-ID retries are idempotent.
- Certificates are filtered per role and recipient on the backend. Fee Collector sees student receipts/No Dues; Class Teacher sees report cards. Root cannot access school operations.
- School branding exposes logo data, theme preset, board and affiliation to all school roles; school Settings and staff accounts stay Global Admin only.

Run `python -m scripts.verify_basic_rbac` after migrations. It creates isolated schools, verifies all six role boundaries plus operational workflows, and removes its own records. It does not replace demo or real school data.
