# Modules Catalog & Commercial Bundles

When Root creates a school, they select a **Bundle** (`BASIC`, `GROWTH`, or `FULL`) which automatically enables that bundle's modules, and can optionally toggle **Add-On** modules.

## 1. Commercial Bundles

| Bundle | Code | Target School | Indicative Pricing (India, 2026) | Included Modules |
| :--- | :--- | :--- | :--- | :--- |
| **Basic** *(Office Operations)* | `BASIC` | Small schools (up to ~300–500 students) replacing paper registers & Excel | ~₹15,000–₹25,000/yr flat | `CORE_SETUP`, `ADMISSIONS`, `SIS`, `ATTENDANCE` (office entry), `FEES_BASIC` (manual + PDF receipts), `CERTIFICATES` (TC, Bonafide, ID Card) |
| **Growth** *(Connected School)* | `GROWTH` | Growing schools (200–1,000 students) wanting portals & automation | ~₹10–₹15/student/month | Everything in **Basic** + `PORTALS` (Teacher, Student, Parent logins), `FEES_ONLINE` (payment gateway), `TIMETABLE`, `HOMEWORK`, `EXAMS`, `NOTIFICATIONS` |
| **Full / Enterprise** | `FULL` | Large schools & multi-branch groups (500–2,000+ students) | ~₹15–₹25+/student/month | Everything in **Growth** + `LMS`, `HR_PAYROLL`, `ACCOUNTING`, `ANALYTICS`, `AUDIT_LOGS`, `MULTI_BRANCH` |

Basic staff access: Global Admin plus Class Teacher, Office Clerk, Fee Collector, Academic Controller and Viewer use the shared school login with fixed module permissions. There is at most one account per staff role. This does not enable Growth self-service portals. See [Basic RBAC](../phases/phase-1/BASIC_RBAC.md).

## 2. Optional Plug-In Add-Ons (Toggled Separately by Root)
| Add-On Module | Code | Indicative Pricing |
| :--- | :--- | :--- |
| Library Management | `LIBRARY` | +₹2,000–₹4,000/yr |
| Transport Management | `TRANSPORT` | +₹3,000–₹6,000/yr |
| Hostel & Mess Management | `HOSTEL` | +₹4,000–₹8,000/yr |
| Clinic / Infirmary | `CLINIC` | +₹2,000–₹3,000/yr |
| Inventory & Asset Management | `INVENTORY` | +₹3,000–₹5,000/yr |

## 3. Mapping Bundles to Development Phases

Current office extension: Basic administrators have expanded SIS/session assessment records, printable student ID/report cards/bonafide certificates through `CERTIFICATES`, and a school-wide timetable generator with lunch, daily/weekly patterns, editable cells and printing under Core Setup. Portals and the broader Growth examination/timetable suite retain their separate scope. See [student profiles and office timetable](../phases/phase-1/STUDENT_PROFILES_AND_TIMETABLE.md).
- **Phase 1 (Current Target — Commercial `BASIC` Bundle):**
  - **Build Step 1:** Root (complete lifecycle: create, bundle, theme, invite, disable, delete) + Global Admin + Sessions + Classes/Sections + Subjects + Teachers + Student Admission (no teacher/student/parent portals yet).
  - **Build Step 2:** Office Attendance and enrollment/session rollover.
  - **Build Step 3:** Basic Fees Manager (`fees`, enabled by `FEES_BASIC`): class/session fee components, FIFO collection, fee register and printable receipts. See `docs/phases/phase-1/BUILD_STEP_3_BASIC_FEES.md`. Notice Board remains subsequent work; certificate history is covered by the current office extension.
The current office extension also includes administrator-managed teacher profiles, multiple employment/previous-school histories, teaching-class eligibility, day-wise teacher schedules, teacher documents and safe timetable teacher swaps. These do not enable teacher self-service portals or HR/payroll. See [teacher profiles and timetable swaps](../phases/phase-1/TEACHER_PROFILES_AND_TIMETABLE_SWAPS.md).

- **Phase 2 (`GROWTH` Bundle):** Teacher, Student & Parent Portals + Timetable + Homework + Exams + Online Fees + Notifications.
- **Phase 3 (`FULL` Bundle):** Classroom/LMS + HR & Payroll + General Accounting + Analytics + Audit Logs + Multi-Branch.
- **Phase 4 (`ADD_ONS`):** Library, Transport, Hostel & Mess, Clinic, Inventory & Assets.

Current Basic office extension includes administrator-only Data Explorer and compact Audit Logs, plus teacher attendance and monthly student attendance history. These do not enable teacher portals or general HR/payroll. See [administrator tools and attendance](../phases/phase-1/ADMIN_TOOLS_AND_TEACHER_ATTENDANCE.md).

Current certificate extension: one school-scoped `certificates` history source supports central issue/search/reprint and student/teacher profile history. Bonafide certificates, teacher experience/relieving letters, CR80 ID cards (single or bulk A4), student TC, No Dues, automatic fee payment proofs and assessment reports use frozen snapshots; no PDF blobs are stored. Class/session subject assignments and mandatory class-teacher first periods are part of Core Setup. See [certificates and class subjects](../phases/phase-1/CERTIFICATES_AND_CLASS_SUBJECTS.md).


Data Migration is a Global Admin System tool for existing-school onboarding, not a separate paid bundle or staff role. It honors CORE_SETUP/SIS/FEES_BASIC entitlements and creates normal domain records using the target school/session. See [Data Migration](../phases/phase-1/DATA_MIGRATION.md).
