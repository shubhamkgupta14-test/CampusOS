# Certificates, class subjects and three-step admissions

Migration: `python -m alembic upgrade head` applies `20261230_0020`. Existing issued student/teacher documents are copied into certificates with their original details and public numbers; old document URLs delegate to the same store. Existing timetable subjects initialize class/session subject assignments. No seed command is run automatically.

Certificates fields: school_id (cascading), academic_session_id, recipient_type STUDENT/TEACHER, student_id or teacher_id, certificate_type, certificate_no, purpose, snapshot_data JSONB, issued_by, issued_at. Internal sequence/request data guarantees serialized unique school numbers and idempotent retries. Exact recipient and same-school session/enrollment checks are mandatory. Snapshot fields explicitly exclude Aadhaar and credentials. Financial/issued history protects recipients from permanent deletion; deleting a tenant still cascades its records.

- GET `/api/v1/school/certificates`: school-scoped summaries; optional student_id, teacher_id, academic_session_id, recipient_type, certificate_type and search.
- GET `/api/v1/school/certificates/{id}`: saved immutable snapshot for preview/reprint.
- POST `/api/v1/school/certificates`: issue with request_id, recipient, document type, optional session/purpose/assessment/issue_date. Type-specific generation roles; CERTIFICATES module required. No update/delete endpoint.

Supported issue types: BONAFIDE (student or teacher/service), ID_CARD (both), TC (student), REPORT_CARD (student, existing assessment required), EMPLOYMENT_CERTIFICATE (teacher). Browser Print / Save PDF generates from the frozen snapshot; no PDF files/blobs are retained in the DB. Profile history and the central page use these same APIs.

Class subjects APIs: GET `/api/v1/school/setup/classes/subject-assignments?academic_session_id=...`, PUT `/api/v1/school/setup/classes/{id}/subjects` with academic_session_id and subject_ids. Global Admin/Academic Controller edit; scheduled subjects cannot be unassigned. Generation includes all configured class subjects and all class sections, reserves every first period for the class teacher, and retains teacher eligibility/conflict/lunch/daily-weekly rules. Cell edits/swaps/deletions cannot violate the subject set or first-period assignment.

Audit deletion: DELETE `/api/v1/audit-logs?confirmation=DELETE%20LOGS` with existing list filters. Global Admin is always own-school scoped; Root may filter all schools. Confirmation is required and one deletion audit record remains.

Verify: backend `python -m pytest -q`, `python -m scripts.verify_basic_rbac`, `python -m scripts.verify_enquiry_flow`; frontend `npm test`, `npm run build`, `npm run lint`.


Student generation permissions: ID_CARD and BONAFIDE = GLOBAL_ADMIN / OFFICE_CLERK; REPORT_CARD = GLOBAL_ADMIN / ACADEMIC_CONTROLLER; VIEWER = View/Print only. TC and teacher generation remain GLOBAL_ADMIN. The coarse document_issuance write resource is followed by a required type-level FastAPI dependency; the shared service and legacy routes repeat the same guard. No other module permissions are widened.

An optional issue_date is stored as snapshot issued_on; issued_at remains the real creation timestamp. Omitting issue_date remains stable for idempotent retries across days. List summaries return frozen issued_by (name), issue_date, and Details / Purpose (assessment for reports, purpose for certificates, class-section/roll for ID cards). View and Print use GET by certificate ID and never regenerate from the live student record. No additional schema migration is needed for these JSONB fields.


## CR80 cards and document refinements

Student ID cards use HTML/CSS at exactly 85.6 x 54 mm landscape or 54 x 85.6 mm portrait. The issue form stores orientation and optional admission-number QR in the immutable certificate snapshot, along with school logo, primary/accent colors, student identity, placement, roll and guardian phone. No Aadhaar or PDF blobs are stored. A single card uses its CR80 print page; bulk printing uses A4 at 100% scale with dashed cut lines (10 landscape or 9 portrait cards per sheet).

`POST /school/certificates/bulk-id-cards` accepts request_id, academic_session_id, class_id, optional section_id, orientation and include_qr. Global Admin and Office Clerk may issue; other roles receive 403. The selected school's active enrolled roster is issued in one transaction. School locking, deterministic per-student request IDs and saved batch options make concurrent/identical retries return the original cards, even after the roster changes. A changed request using the same request ID returns 409. The central Documents & Certificates page opens this class/section-filtered generator; individual Student Documents uses the same card renderer and certificate store.

History has inline Session and Document Type filters (Recipient additionally on the central page). Details/Purpose participates in search and sorting. View and Print are icon-only buttons with accessible labels/tooltips. Teacher document options include Bonafide, ID card, Experience letter and Relieving letter; legacy employment certificate history is retained. Relieving letters require a last working date; an end date before the joining date is rejected. TC uses a transfer-specific reason field/default.

Report cards show labeled identity fields and Subject | Maximum | Obtained | Grade. Remarks are omitted from the printed report and newly saved subject snapshots. Percentage appears in a separate highlighted line. Grades use percentage thresholds A+ >=90, A >=80, B+ >=70, B >=60, C+ >=50, C >=40, D >=33 and F below 33; the Assessment Results table uses the same bands. Newly generated reports freeze their grades.

Global Admin Settings supports name, unique uppercase school code, address, affiliation number, email, phone, website and an embedded PNG/JPEG/WebP logo (250 KB, at most 2048 px). Changing the login school code does not rewrite previously generated IDs or document snapshots. Document headers show the saved colored logo; a grayscale low-opacity watermark appears only when that snapshot has a logo. School profile changes affect future documents only.


## No Dues and payment proofs

`NO_DUES` is available from Issue document in both Student and Teacher Documents tabs and the central page, for Global Admin only. Student issuance checks all-session fee clearance and configuration; teacher issuance requires `clearance_confirmed=true`. The date is today's verified clearance date. `FEE_RECEIPT` is generated automatically from an atomic payment and reuses the frozen month/component breakdown, cash, discounts and reason. Existing receipt history is backfilled by `20270101_0021`. Financial receipt documents are filtered and denied for document readers without fee access. Fee Collector reads receipts through Fees; broader document access remains unchanged.

School titles use the Trebuchet MS / Segoe UI / Arial sans-serif stack. Logo watermarks use a larger 58% field at 11% opacity (ID cards 46% at 10%); no-logo snapshots have no watermark. Bulk cards retain true CR80 dimensions with a 1.5 mm gap and cut lines; 10 landscape or 9 portrait cards fit A4 at 100% scale.


## Pending-fee review and saved receipt selection

A blocked student No Dues issue returns HTTP 409 with `detail.code = NO_DUES_PENDING_FEES`, student name/code, selected session name, previous_due, total_due and session groups containing only unpaid month/component lines. Totals sum each session's own due once, never cumulative previous_due values. Global Admin remains the only issuer. The issue modal consumes this structured response without an error toast and opens a nested Pending fees modal; closing it preserves the issue form and background scroll lock. Other errors retain normal feedback.

Issue document -> Fee receipt lists the selected student's existing payment-proof documents, with All sessions initially selected and an optional session filter. View/Print loads the saved certificate snapshot; this path performs GET only and cannot create a payment or duplicate certificate. It is available for Global Admin within the issuing flow. Read-only users keep their existing history access, and non-finance roles remain excluded. Saved-receipt loading uses a dedicated four-column skeleton.
