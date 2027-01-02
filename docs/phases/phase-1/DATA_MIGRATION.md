# Data Migration / Bulk Import

## Operator flow

1. Sign in as Global Admin and open **System -> Data Migration**.
2. Choose the current active session or an upcoming session. Expired/inactive past sessions are excluded.
3. Download the template. Remove its example rows before entering real records.
4. Upload one four-sheet workbook, or use the per-entity tabs for individual CSV/single-sheet XLSX files.
5. Validate, review entity counts and row/field errors, correct the files and validate again.
6. Confirm & import. An explicit Skip invalid rows checkbox permits only valid rows and valid dependencies.
7. Review completion counts/opening dues, then use the Classes, Teachers, Students and Fees links. Students/Fees links select the imported session; ordinary navigation still defaults to the active session.
8. Assign teacher class/section eligibility and class teachers. Configure current-session fee structures. Opening dues can be collected immediately.

Existing students/staff retain their legacy references. Import creates profiles, not login accounts. It inserts new student identities and Active target-session enrollments directly; no admissions applications are created. Legacy profiles may be incomplete and can be completed later. New admissions keep their existing mandatory-field rules.

## Template vocabulary and model mapping

Use the downloaded v1 headers. Names deliberately follow an import vocabulary with explicit mapping to the existing models, rather than copying external column names into new duplicate models.

| Sheet | Template headers | Mapping |
| --- | --- | --- |
| Classes & Sections | `title`, `division`, `room_label`, `seat_limit` | `SchoolClass.name`, `Section.name`; room/capacity on the section, or on the class when division is blank |
| Subjects | `code`, `title`, `category`, `class_titles` | `Subject.code/name/category`; comma-separated titles create target-session `ClassSubject` links |
| Teachers | `staff_reference`, `display_name`, `mobile`, `email_address`, `birth_date`, `qualifications`, `job_title`, `subject_reference`, `residential_address`, `emergency_name`, `emergency_phone` | `Teacher.employee_code/full_name/phone/email`, existing `profile_data` fields and `teacher_subjects` |
| Students & Dues | `student_reference`, `display_name`, `sex`, `birth_date`, `class_title`, `division`, `register_number`, `guardian`, `guardian_mobile`, `opening_balance`, `residential_address`, `emergency_name`, `emergency_phone` | `Student.admission_no/full_name/gender/dob/guardian_name/guardian_phone/profile_data` plus `StudentEnrollment` placement and opening balance |

All template headers must appear in every entity file; optional cells may be blank. Required values: class title; subject code/title; teacher staff reference/name; student reference/name/class/roll/guardian/guardian phone. Header comments describe required values and formats. Dates use YYYY-MM-DD (native Excel date cells also work). Keep identifiers and phones as text.

Subjects use CORE, ELECTIVE or ACTIVITY (blank defaults to CORE). Blank section is allowed during migration. Roll numbers are positive integers and unique within school/session/class/section. Opening balances are nonnegative, at most two decimal places; blank means zero. Teacher qualifications are linked to the primary subject, while class/section eligibility stays empty until explicitly assigned by academic staff.

Class detail API/modals expose the imported room/capacity; Subject detail API/modals expose category. Their loading layouts include the same fields.

## Dependency and duplicate handling

Order is always Classes/Sections -> Subjects/ClassSubject -> Teachers/qualifications -> Students/Enrollments, regardless of upload part order.

- References can resolve to this school's existing setup or valid earlier rows in the upload.
- Invalid parent rows do not become references for later rows. Skip invalid never creates orphan children.
- Class/section pairs must be distinct; multiple sections may share one class. Compatible existing classes/sections are reused without overwriting their metadata. Omit a conflicting setup row to reuse the existing record.
- Student references, staff references and subject codes are checked case-insensitively against both the upload and the school database. Duplicate non-empty teacher emails and duplicate roll placements are rejected.
- Existing students, teachers and subjects are never overwritten. Use Promotion/Rollover for an already enrolled CampusOS student's next session; import is for previously external identities.
- Root and all five Basic staff roles receive 403 from every migration endpoint. Only school Global Admin has navigation/page/API access. CORE_SETUP is required; student imports require SIS, and positive opening balances require FEES_BASIC.

## API

All routes are under `/api/v1/migration` and enforce Global Admin plus an owned school.

- `GET /template`: four-sheet styled XLSX, one example per sheet, frozen headers, comments and text formatting.
- `POST /validate`: memory-only multipart fields `academic_session_id`, plus either file `workbook`, or named files `classes`, `subjects`, `teachers`, `students`. Individual uploads may omit other entities. Returns `summary`, `valid_by_entity`, `valid_count`, `invalid_count`, `error_count`, `errors: [{sheet,row,field,message}]` and `validation_key`. Validation never writes domain data.
- `POST /commit`: resend the same files/session with UUID `request_id`, `validation_key`, and optional `skip_invalid` (`true`/`false`, default false). Revalidates under the school lock and commits one transaction. Returns `imported` counts (including sections/enrollments), `opening_total`, `skipped`, `session_name`, `replayed`.

The validation key binds the exact files to school and session; it is not trusted as proof of validity. Commit always repeats database validation. Same request ID/same content is idempotent, including concurrent requests and a lost response; conflicting reuse returns 409. Unknown fields, including supplied school IDs, are rejected. Unexpected errors roll back every domain insert, batch entry and audit entry.

A batch stores school/session/request IDs, content fingerprint, skip choice and aggregate result only. It never stores spreadsheet bytes, staging rows or an entire raw upload JSON. One human-readable audit event per completed batch uses `BULK_MIGRATION_COMPLETED`; per-record audit generation is suppressed only for that transaction.

## Opening dues and collection

`previous_due` already exists as a calculated ledger response, not as a database column. Imported carry-forward debt is stored once in `student_enrollments.opening_balance NUMERIC(12,2)`, default zero with a nonnegative constraint. Identity and historical placement remain separate.

- `opening_due` is that enrollment's unsettled opening balance; `enrollment_due` is its opening due plus its current-session fee due.
- Register `previous_due` includes the current enrollment's opening due and each earlier enrollment's own outstanding charges once. `session_fees` excludes opening debt; `due` combines previous and current-session due.
- `CollectionInput.opening_amount` defaults to zero and settles opening debt separately from FIFO tuition and Other components. It uses normal payment/discount/idempotency rules and immutable receipts.
- Opening allocations have `component_id = NULL`, `month_key = NULL` and receipt kind OPENING. A check constraint prevents a month on such an allocation. No artificial class-wide fee component is created.
- Opening-only payments do not lock an unconfigured class's fee structure. Actual component payments retain structure locks.
- Fee history, the annual current-session dashboard and No Dues include opening balances. Monthly tuition cells remain tuition-only. Promotion carries remaining debt through history without copying opening amounts onto the next enrollment.
- No Dues displays the existing pending-fees modal, including a named opening-balance line, until all debt clears.

## Bounds and deployment

Files are parsed in memory with openpyxl/csv and defused XML support. A dedicated bounded multipart reader avoids UploadFile disk spooling. Limits: 2 MB/file; 9 MB/request; four entity files or one workbook; 10,000 physical data rows/sheet; 30 MB expanded XLSX; bounded cell/header sizes. Unknown sheets/headers, formulas, macros and malformed archives are rejected. No temporary spreadsheets are written to disk or Postgres.

Install backend requirements, run `python -m alembic upgrade head` (0025), and restart both services. No reseeding is needed. Schema additions are class/section room/capacity, subject category, enrollment opening balance, nullable opening-payment allocations and `migration_batches`. A downgrade refuses to discard populated opening debt/payment history.

## Verification

Run `python -m pytest -q`, `python -m scripts.verify_migration`, `python -m scripts.verify_basic_rbac` and `python -m scripts.verify_fees` from backend. Live verification uses isolated temporary schools and removes them. It covers no-write validation, all-role/tenant/module boundaries, direct enrollments, references, receipts/dues, concurrent retry, stale preview, explicit skip, history carry-forward and injected rollback.

Frontend checks: lint, test, production build and `test:responsive`. UI tests cover session eligibility, multipart files, invalid-row blocking, confirmation, safe retry, changed-file/session invalidation and opening-fee collection.

`alembic check` reports six pre-existing missing student-attendance indexes. No new migration-module column/type mismatch is reported; those unrelated attendance indexes are outside this feature.

Completed checks: 203 backend tests, 178 frontend tests, 227 Chromium responsive checks, Ruff/ESLint, production build, and live migration/RBAC/fees acceptance scripts passed. Newly introduced Excel/XML packages had no reported OSV advisories at review time.
