# Administrator tools and attendance

## Access

Data Explorer (`/data-explorer`) is Global Admin only. Root and every Basic staff role receive 403 from all explorer APIs. Global Admin searches and edits only their own school. Sessions management is visible only to Global Admin and Academic Controller; read-only session lookup APIs remain available for module filters.

Audit records are immutable. Root and Global Admin may confirm deletion of filtered audit history, retaining a deletion entry. Views: `/audit-logs` for Global Admin, `/root/audit-logs` for Root. Root can filter all schools by public school code. Global Admin is restricted to their own school. Other roles receive 403. Audit records contain no request payloads, password hashes, Aadhaar, raw JSON diffs or operational record UUIDs in the list response.

## Audit storage

Migration `20261229_0018` adds `audit_logs` and `teacher_attendance`. Migration `20261230_0019` adds sanitized `changes` snapshots. Audit summaries are generated on the backend at write time. ORM changes are captured before flush in the same transaction; a failed transaction rolls back its audit records. Login, teacher attendance upserts and bulk school deletion write explicit summaries. Successful sign-in records LOGIN after authentication/MFA completion.

The platform audit ledger is an intentional exception to the tenant-table cascade rule: nullable `school_id` uses ON DELETE SET NULL so Root retains school-deletion history. A public school-code snapshot remains. Operational attendance tables retain non-null cascading school IDs. Audit records are never editable from the UI or Data Explorer. Confirmed deletion uses the dedicated scoped audit API.

Audit list columns: Time, Actor, Role badge, Module, Action badge and a truncated single-line Details summary with a tooltip. Root also sees School. Filters: date range, module, action, role, school code for Root, and summary/actor search. Pagination supports 25/50/100 records. Row click opens a centered read-only change modal: old values in rose and new values in emerald, limited to changed allowlisted fields. No full payload or JSON tree is rendered.

## Data Explorer API

- GET `/api/v1/data-explorer/schema`: strict `EDITABLE_SCHEMA_REGISTRY` table and field definitions.
- GET `/api/v1/data-explorer/search?q=...`: counts and three preview records per allowlisted table.
- GET `/api/v1/data-explorer/{table}?q=...&page=1&limit=25`: school-scoped server pagination.
- PATCH `/api/v1/data-explorer/{table}/{record_id}`: rejects unknown/immutable fields, locks the school, validates fields, commits changes and audit summaries atomically.

The twelve tables are Students, Enrollments, Teachers, Admissions, Classes, Sections, Subjects, Sessions, Fee Components, Fee Payments, Attendance and Timetable. Public identifiers and resolved names appear in visible columns. Operational UUIDs are used only internally for row targeting; school IDs, password hashes and profile JSON are not returned. Foreign names participate in search within the same school.

Quick edits cover student identity/contact/date/gender fields, teacher names/phone, admission guardian information before enrollment, enrollment remarks, class/section/subject names and subject codes, session names/dates, and fee-component names/amounts. Session and fee changes call the existing module services to retain date validation and payment locks. Text/date/enum/number editors come from the registry. Enrolled admissions remain locked.

Payments, attendance, timetable, roll numbers, placements and foreign relationships are read-only in Explorer. Their dedicated module flows retain receipt immutability, holiday checks, enrollment history, unique roll numbers and teacher-conflict checks. System IDs, timestamps, school ownership, password hashes and receipt numbers cannot be patched. Only changed editable fields are submitted; saves require confirmation.

## Attendance

Attendance offers Students/Teachers selection. Both registers use descending dates from the selected day to the first day of the month, P/A/L/H semantic badges, Sunday/holiday gray cells and ordinary event highlighting. Saving student or teacher attendance requires a centered confirmation modal.

Global Admin marks all teacher records. Class Teacher marks only their own record for today; the backend requires exactly one same-school teacher record with a case-insensitive exact match to the login email. Missing/ambiguous links return 409, foreign teacher IDs or past/future self-marking return 403. Sundays and declared holidays reject writes. Teacher writes use the school lock and a unique school/teacher/date upsert. Viewer and Academic Controller retain read-only attendance.

The student Attendance profile tab provides a month selector, recorded-day status widgets, attendance-rate summary, graph and daily records. It follows Attendance read permission. Dashboard attendance charts toggle between Students and Teachers. Teacher Aadhaar reveal is available only to Global Admin/Office Clerk and resets when changing records; read-only roles still receive masked API values and no reveal control.

## Verify

From backend: `python -m alembic upgrade head`, `python -m pytest -q`, `python -m scripts.verify_basic_rbac`, `python -m ruff check app tests scripts`.

From frontend: `npm test`, `npm run build`, `npm run lint`.

The live verifier creates isolated schools, checks all six roles plus Root, validates cross-school denial and audit isolation, and removes its own school/audit fixtures afterwards. It does not reseed school data.

Audit detail API: `GET /api/v1/audit-logs/{id}` enforces the same ROOT/own-school GLOBAL_ADMIN boundary. List entries include only an internal audit ID for opening the modal, never operational record UUIDs or change payloads. Lists support allowlisted header sorting through `sort_by` and `sort_direction`. Attendance month filters show today through day 1 for the current month and month end through day 1 for historical months; today labels only appear on the actual current date.

Data Explorer list accepts `sort_by` (visible allowlisted column only) and `sort_direction=asc|desc`, sorting before pagination. Teacher attendance lookup includes public assigned class/section labels for the register filters. Attendance audit changes compare scoped old/new status counts; profile/theme updates snapshot only explicitly approved individual scalar fields.
