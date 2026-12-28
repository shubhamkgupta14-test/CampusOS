# Roles & End-to-End User Journey

## 1. Roles Overview (15 Roles Total, Built Progressively)

### Phase 1 Roles (Active Now — No Student/Teacher/Parent Portals Yet)
1. **Root (`ROOT`)** — Platform owner (`school_id = NULL`). Logs in at `/root/login`. Creates schools, picks bundle (`BASIC`/`GROWTH`/`FULL`) + theme, invites initial Global Admin, disables/reactivates schools, and deletes schools cleanly.
2. **Global Admin (`GLOBAL_ADMIN`)** — School owner (single `school_id`). Logs in at `/login` with `school_code`. Overrides school theme/details, completes mandatory setup (Session → Classes/Sections → Subjects), adds teachers & students, and in Build Step 2 operates office attendance, basic fees, and certificates.

### Phase 2 Roles (Connected School Portals)
3. **Class Teacher / Subject Teacher** — Daily attendance, timetable, homework, marks entry.
4. **Student** — Own timetable, attendance, homework, marks, fee status.
5. **Parent / Guardian** — Linked child(ren) tracking, alerts, online fee payment.
6. **Principal / Vice Principal** — Approvals, result publishing, dashboards.
7. **IT Admin** — Account invites, resets, technical settings.
8. **Registrar / Admission Officer** — Inquiries, applications, enrollments.
9. **Accountant / Finance Officer** — Fee structures, invoicing, collections, dues.
10. **HR / Receptionist** — Staff attendance, leaves, visitor logs.

### Phase 4 Roles (Add-On Modules)
11. **Librarian** (`LIBRARY`)
12. **Transport Manager** (`TRANSPORT`)
13. **Hostel Warden** (`HOSTEL`)
14. **Clinic Nurse / Doctor** (`CLINIC`)
15. **Store / Asset Manager** (`INVENTORY`)

## 2. End-to-End User Journey (Phase 1 Scope)

Global Admin sees a school overview with incomplete setup guidance, monthly/annual fees, today's attendance, academic dates and recorded top results. List filters/sorting are in a shared right-side panel; search and pagination remain on the page. See [dashboard and list controls](../phases/phase-1/DASHBOARD_AND_LIST_CONTROLS.md).

The office extension adds two-step final enrollment, a full student record page (Overview, Documents, Academic History, Fees, Assessment Results), same-school sibling matching and session/assessment results. Administrators generate and reprint student ID cards, report cards and bonafide certificates. School-wide timetables support lunch, daily/weekly patterns, a teacher assignment table, validated teacher swaps, cell edits and printing. Teacher records open an individual page with employment history, teaching-class eligibility, day-wise schedule and generated documents. Student history supports multiple previous schools with years. See [teacher profiles and timetable swaps](../phases/phase-1/TEACHER_PROFILES_AND_TIMETABLE_SWAPS.md). See [student profiles and timetable](../phases/phase-1/STUDENT_PROFILES_AND_TIMETABLE.md) for endpoints, validation and scope.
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
