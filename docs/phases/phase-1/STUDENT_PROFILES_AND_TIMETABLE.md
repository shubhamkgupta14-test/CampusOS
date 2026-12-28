# Student profiles, final enrollment and office timetable

This extension is explicitly included in the current school-office build. Student, parent and teacher portals, document generation and the full Growth examination/timetable suite remain separate work.

## Student pages

- Student table rows open `/students/{student_id}` instead of a detail modal. Existing `?student=` links redirect to the page. List edit/delete actions and placement-history protection remain available.
- Tabs: **Info**, **Documents**, **Academic Details**, **Fees Details**, **Marks Record**. The selected tab is stored in the `tab` query parameter.
- Info separates identity, parents/guardian, address/medical, emergency contact, previous education and siblings. Aadhaar numbers are masked by default, with an administrator reveal button. Full Aadhaar and profile fields are excluded from list responses.
- Siblings match either parent's 12-digit Aadhaar against either parent field of other students in the same school. Empty values do not match, and no parent identifiers are returned with sibling summaries.
- Academic Details uses one collapsible panel per session: class/section, roll number, status, recorded marks, percentage and remarks. Editing remarks does not change historical placement. Existing rollover outcomes determine historical status.
- Marks Record lists each session's subjects, assessment names, obtained/maximum marks and remarks. Administrators can add, edit with confirmation, or delete with confirmation. Duplicate subject/assessment entries within one enrollment are rejected; marks must be between zero and the positive maximum.
- Fees Details reuses the existing all-session ledger, collection modal and immutable receipts. No second fee ledger is created.
- Documents intentionally contains disabled Student ID card, Student report card and Student certificate options, with an empty state. Upload/generation is not implemented in this extension.

## Final enrollment

Enquiry remains four fields. The final Enroll Student modal has two steps: academic placement, then grouped student/family information.

Required at final enrollment: student Aadhaar; father's name and Aadhaar; mother's name and Aadhaar; emergency contact name and phone. Student and parent Aadhaar numbers must be distinct 12-digit values. Existing enquiry identity/guardian and session/class/roll requirements still apply; section is optional.

Optional additional information: gender, date of birth, residential address, blood group, previous school name/address, last class attended and previous results/percentage. Blank values are saved as null. Student Aadhaar cannot be reused by another student in the same school. Admission enrollment remains atomic and generates the admission number as before.

Existing students are preserved without invented personal data. Missing values display Not provided. Updating a previously complete profile cannot remove mandatory family/emergency details. Permanent profile edits use a separate endpoint and do not change any session placements.

## Storage and endpoints

- Migration `20261228_0012`: `students.profile_data` (JSON, default empty object), nullable gender/date of birth, `student_enrollments.remarks`, `student_results`, `timetable_slots`.
- Migration `20261228_0013`: `timetable_plans`, preserving weekdays and period configuration so fully free periods remain visible.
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
| POST | `/school/timetable/generate` | Generate and atomically save a schedule |
| DELETE | `/school/timetable/{slot_id}` | Delete one scheduled lesson, retaining its free-period cell |

Enrollment now accepts a required `profile` object alongside existing placement fields. Profile keys: `aadhaar`, `father_name`, `father_aadhaar`, `mother_name`, `mother_aadhaar`, `address`, `blood_group`, `emergency_contact_name`, `emergency_contact_phone`, `previous_school_name`, `previous_school_address`, `previous_class`, `previous_marks`.

## Timetable behavior

- `/timetable` displays the active, unexpired academic session. Select a class/section to view its weekly grid; the paginated period list supports search, sorting and subject/teacher/day filters.
- Add timetable asks for weekdays, periods per day, start time, lesson duration in minutes, and repeated teaching-load rows (class, optional section, subject, assigned teacher, periods per week).
- The selected teacher must already teach the selected subject in Teachers. Whole-class lessons conflict with all sections of that class; different sections can run simultaneously with different teachers.
- Generation uses a bounded constraint search. It satisfies the requested weekly counts, spreads lessons across days where possible, and checks half-open clock intervals for both teacher and class conflicts. Different period labels or start times cannot conceal an overlap. A shared school lock serializes concurrent generation requests.
- Existing lessons outside the selected scopes remain constraints. Replacing selected scopes requires an explicit checkbox and confirmation; their entire schedules are replaced together only after a valid solution exists. Failed or infeasible generation preserves both old lessons and plan configuration.
- Unused cells remain Free. This version schedules contiguous lesson slots from the selected start time; breaks, rooms, teacher availability calendars and elective groups are not configured yet. No hidden exceptions to overlap checks are used.
- Bounds: 1–12 periods/day, 5–120 minutes/period, distinct weekdays, at most 60 teaching-load rows and 200 weekly periods per generation. A bounded search failure asks the administrator to reduce the load or generate fewer classes together.

## Apply and verify

The annual RDHS sample seed now includes complete synthetic profiles, 12 sibling families, session remarks/results and six conflict-checked timetable plans. Run `python -m app.seed_academic_demo --preview` to inspect counts without writes. `python -m scripts.verify_academic_seed` checks actual persistence in an isolated transaction and always rolls it back. To rebuild marked demo schools explicitly, use `python -m app.seed_academic_demo --replace-seeded`; that command replaces their existing demo data. Base `python -m app.seed` remains the Root/catalog seed, and the older monthly seed is unchanged.

Legacy seed recovery: older theme saves could remove `theme_config.demo_seed`. Replacement can recognize such a target only when its original deterministic school ID and all generated session/class/student/enrollment IDs match the annual fixture; this includes `DEMO-CAMPUS` subsequently renamed to `RDHS`. `--repair-seed-marker` performs the same checks and restores only metadata, preserving all school records and the current theme. Recovery is development-only and cannot be forced for unrelated or partially matching schools.

From `backend`:

```powershell
python -m alembic upgrade head
python -m pytest -q
python -m scripts.verify_student_records_timetable
```

The verification script uses synthetic, isolated tenants and removes them afterwards. It tests final enrollment validation, duplicate prevention, sibling/tenant isolation, session results/remarks, fee-history reuse, existing schedule conflicts, failed replacement preservation and concurrent generation.

From `frontend`:

```powershell
npm test
npm run build
npm run lint
```
