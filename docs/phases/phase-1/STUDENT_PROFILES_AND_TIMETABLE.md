# Student profiles, final enrollment and office timetable

This extension is included in the current school-office build. Student, parent and teacher portals and the full Growth examination/timetable suite remain separate work.

Current dashboard, filter-panel, attendance and teacher-grid behavior is described in [dashboard and list controls](DASHBOARD_AND_LIST_CONTROLS.md).

Teacher profiles, teaching-class eligibility and safe teacher swaps are described in [teacher profiles and timetable swaps](TEACHER_PROFILES_AND_TIMETABLE_SWAPS.md).

## Student pages

- Student table rows open `/students/{student_id}` instead of a detail modal. Existing `?student=` links redirect to the page. List edit/delete actions and placement-history protection remain available.
- Tabs: **Overview**, **Documents**, **Academic History**, **Fees**, **Assessment Results**. Existing `info`, `documents`, `academics`, `fees` and `marks` query keys remain compatible.
- Info separates identity, parents/guardian, address/medical, emergency contact, previous education and siblings. Aadhaar numbers are masked by default, with an administrator reveal button. Full Aadhaar and profile fields are excluded from list responses.
- Siblings match either parent's 12-digit Aadhaar against either parent field of other students in the same school. Empty values do not match, and no parent identifiers are returned with sibling summaries.
- Academic Details uses one collapsible panel per session: class/section, roll number, status, recorded marks, percentage and remarks. Editing remarks does not change historical placement. Existing rollover outcomes determine historical status.
- Assessment Results uses collapsible Session → Assessment → Subject tables. The current session is open by default; historical sessions are collapsed. Each assessment shows its own totals and percentage. Administrators can add, edit with confirmation, or delete with confirmation. Duplicate subject/assessment entries within one enrollment are rejected; marks must be between zero and the positive maximum.
- Fees Details reuses the existing all-session ledger, collection modal and immutable receipts. No second fee ledger is created.
- Documents generates Student ID cards, assessment-specific report cards and bonafide enrollment certificates. Choose an enrollment/session and, for report cards, an assessment with existing results. Certificates support an optional purpose. Print / Save PDF opens an isolated print preview; generated records can be reprinted from the paginated document history. Photo upload and transfer certificates are outside this extension.
- Documents are immutable server-created snapshots with school-scoped sequential numbers and idempotent request IDs. Changing a student or result afterwards does not change an issued document. Aadhaar is excluded. Issuance requires the existing `CERTIFICATES` module and Global Admin role. Issued documents prevent permanent student deletion.

## Final enrollment

Enquiry remains four fields. The final Enroll Student modal has two steps: academic placement, then grouped student/family information.

Required at final enrollment: student Aadhaar; father's name and Aadhaar; mother's name and Aadhaar; emergency contact name and phone. Student and parent Aadhaar numbers must be distinct 12-digit values. Existing enquiry identity/guardian and session/class/roll requirements still apply; section is optional.

Optional additional information: gender, date of birth, residential address, blood group, multiple previous schools with name/address, start/end years, last class attended and previous results/percentage. Blank values are saved as null. Student Aadhaar cannot be reused by another student in the same school. Admission enrollment remains atomic and generates the admission number as before.

Existing students are preserved without invented personal data. Missing values display Not provided. Updating a previously complete profile cannot remove mandatory family/emergency details. Permanent profile edits use a separate endpoint and do not change any session placements.

## Storage and endpoints

- Migration `20261228_0012`: `students.profile_data` (JSON, default empty object), nullable gender/date of birth, `student_enrollments.remarks`, `student_results`, `timetable_slots`.
- Migration `20261228_0013`: `timetable_plans`, preserving weekdays and period configuration so fully free periods remain visible.
- Migration `20261228_0014`: `student_documents`, storing school/student/enrollment links, kind, sequential document number, idempotent request ID and immutable print snapshot.
- `student_results`: school ID, enrollment ID, subject ID, assessment name, obtained/maximum marks, remarks; unique school/enrollment/subject/assessment. Results belong to an enrollment, never to the admission pipeline.
- Every new tenant table has a non-null cascading school ID. Foreign-key references and all API lookups are checked within the signed-in school. School deletion removes the new records too.

All endpoints are below `/api/v1`, for Global Admin only:

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/school/students/{student_id}` | Full profile, sibling summaries and session/result history |
| PATCH | `/school/students/{student_id}/profile` | Permanent identity and typed `profile` fields |
| PATCH | `/school/students/{student_id}/enrollments/{enrollment_id}/remarks` | Session remarks only |
| POST | `/school/students/{student_id}/results` | Add a result |
| PUT / DELETE | `/school/students/{student_id}/results/{result_id}` | Edit/delete the owned result |
| GET | `/school/timetable?academic_session_id=...` | Current session's scheduled periods |
| GET | `/school/timetable/plans?academic_session_id=...` | Saved school-day configurations |
| POST | `/school/timetable/generate-school` | Generate every class/section atomically; rejects missing groups |
| GET | `/school/timetable/available-teachers` | Current teacher, available assignment rows and busy teacher swap candidates |
| PUT | `/school/timetable/cell` | Assign/change/clear a cell, rechecking availability under the school lock |
| PUT | `/school/timetable/cell/swap` | Exchange two teachers atomically, validating both assignments and stale selections |
| DELETE | `/school/timetable/{slot_id}` | Legacy deletion; clears the daily-repeat group when applicable |
| GET / POST | `/school/students/{student_id}/documents` | List issued documents / generate a snapshot |
| GET | `/school/students/{student_id}/documents/{document_id}` | Read the owned immutable printable document |

Enrollment now accepts a required `profile` object alongside existing placement fields. Profile keys: `aadhaar`, `father_name`, `father_aadhaar`, `mother_name`, `mother_aadhaar`, `address`, `blood_group`, `emergency_contact_name`, `emergency_contact_phone`, `previous_school_name`, `previous_school_address`, `previous_class`, `previous_marks`, `previous_schools`. Each previous-school row has school name/address, start/end years, class and results. Legacy single-school fields remain compatible.

## Timetable behavior

- `/timetable` displays editable class/section grids for the active, unexpired session. There is no individual-period row list. Filter to one group or view all groups. Print timetable prints the visible grids with school/session headings; editing controls are excluded from print.
- Generate school timetable is a two-step flow. First choose **Weekly rotation** (different daily arrangements) or **Daily repeating** (identical subjects/teachers/periods every selected day), weekdays, teaching periods/day, start time, lesson duration, and optional lunch position/duration. Lunch is additional to the teaching-period count.
- The second step includes every school class/section automatically. Classes with sections require each section; classes without sections use a whole-class scope. Each group has subject loads, an optional preferred teacher or Auto-assign, and periods/week or periods/day according to the selected pattern. Each subject appears once per group. Preferred and automatically selected teachers must be qualified for the subject and eligible for the class.
- Generation uses bounded constraint search and actual clock intervals, including the lunch offset. Weekly mode spreads lessons across days; daily mode schedules each period across all selected weekdays as one bundle. Teacher/class overlaps are rejected even with different period labels or start times. Whole-class lessons conflict with every section of that class.
- Replacement requires an explicit checkbox and confirmation, applies to the entire session, and commits only after a full valid solution is found. Failed generation preserves the existing plans and lessons. A shared school lock serializes generation and cell edits. The older `/school/timetable/generate` endpoint remains for existing selected-scope integrations; the application uses `/generate-school` exclusively.
- Every lesson/free cell has a pencil action. The editor chooses a subject and shows a teacher table: current assignment first, idle teachers with Assign actions, then busy teachers with their conflicting class/time and eligible Swap actions. There is no teacher dropdown. Swaps validate qualifications and teaching-class eligibility on both sides, identical lesson times and matching daily patterns before committing both changes atomically. The server recomputes availability at save and returns 409 if another administrator assigned that teacher meanwhile. Saved plan coordinates determine lesson times; clients cannot bypass lunch by sending arbitrary intervals.
- Weekly cell edits affect one day. Daily-repeating edits apply to that period on every school day, with availability checked across all of them. Clearing a cell preserves the free-period grid. Class detail modals show the active timetable's actual subject, teacher and day/period assignments.
- Plan JSON retains `schedule_mode`, `lunch_after_period` and `lunch_duration`; older plans default to weekly mode without lunch. Bounds are 1–12 periods/day, 5–120 minutes/lesson, up to 120 minutes/lunch, 240 teaching-load rows and 600 scheduling units (weekly lessons or repeating daily lessons). Rooms, elective groups and availability calendars are not configured.

## Apply and verify

The annual RDHS sample seed now includes complete synthetic profiles, 12 sibling families, session remarks/results and six conflict-checked timetable plans. Run `python -m app.seed_academic_demo --preview` to inspect counts without writes. `python -m scripts.verify_academic_seed` checks actual persistence in an isolated transaction and always rolls it back. To rebuild marked demo schools explicitly, use `python -m app.seed_academic_demo --replace-seeded`; that command replaces their existing demo data. Base `python -m app.seed` remains the Root/catalog seed, and the older monthly seed is unchanged.

Legacy seed recovery: older theme saves could remove `theme_config.demo_seed`. Replacement can recognize such a target only when its original deterministic school ID and all generated session/class/student/enrollment IDs match the annual fixture; this includes `DEMO-CAMPUS` subsequently renamed to `RDHS`. `--repair-seed-marker` performs the same checks and restores only metadata, preserving all school records and the current theme. Recovery is development-only and cannot be forced for unrelated or partially matching schools.

From `backend`:

```powershell
python -m alembic upgrade head
python -m pytest -q
python -m scripts.verify_student_records_timetable
python -m scripts.verify_documents_timetable
python -m scripts.verify_teacher_profiles_swaps
```

The verification script uses synthetic, isolated tenants and removes them afterwards. It tests final enrollment validation, duplicate prevention, sibling/tenant isolation, session results/remarks, fee-history reuse, existing schedule conflicts, failed replacement preservation and concurrent generation.

The documents/timetable verifier additionally checks immutable/idempotent snapshots, all-school scope enforcement, lunch gaps, daily patterns, idle teacher suggestions, class assignment details and concurrent conflicting cell saves.

From `frontend`:

```powershell
npm test
npm run build
npm run lint
```
