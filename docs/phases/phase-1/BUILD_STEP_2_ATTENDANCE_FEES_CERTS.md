# Phase 1 — Build Step 2: Office Attendance, Basic Fees & Certificates

Fees implementation is now tracked as [Build Step 3: Basic Fees Manager](BUILD_STEP_3_BASIC_FEES.md). Its fee_components/payment/allocation design supersedes the earlier fee_heads/structures/invoices sketch below. Certificates and notices are not included in the fees build.

The current office extension implements immutable printable student ID cards, assessment report cards and bonafide certificates in the student's Documents tab. Transfer certificates and notices remain later work. See [student profiles and timetable](STUDENT_PROFILES_AND_TIMETABLE.md).

**Goal:** Complete the commercial **`BASIC`** bundle so small schools have immediate daily value (replacing paper attendance registers, fee ledgers, receipts, and certificate typing)—still operated by the school office / Global Admin before portals are added in Phase 2.

## 1. Attendance (Office Entry)
- **Database:** `student_attendance` (`school_id`, `academic_session_id`, `class_id`, `section_id`, `student_id`, `attendance_date`, `status` [`PRESENT`\|`ABSENT`\|`LATE`\|`LEAVE`], `remarks`).
- **Features:**
  - Filter by Active Session, Class, Section, and Date.
  - One-click mark all Present + toggle individual students.
  - Simple monthly attendance summary per student.

## 2. Basic Fee Collection & Printable Receipts
- **Database:**
  - `fee_heads` (`Tuition`, `Admission`, `Exam`, `Misc`)
  - `fee_structures` (per `academic_session_id` + `class_id`)
  - `fee_invoices` (student dues generated per term/month)
  - `fee_payments` (`invoice_id`, `amount`, `mode` [`CASH`\|`BANK_TRANSFER`\|`CHEQUE`\|`UPI_MANUAL`], `reference_no`, `receipt_no`, `paid_at`)
- **Features:**
  - Record manual payments, auto-generate sequential receipt numbers, print clean PDF receipt inside `<Modal size="lg"/>`.
  - Dues report filtered by Class/Section.

## 3. Certificates & Basic Notice Board
- **Database:** `certificates` (`student_id`, `type` [`BONAFIDE`\|`TC`\|`ID_CARD`], `certificate_no`, `issued_at`), `notices` (`title`, `body`, `published_at`).
- **Features:**
  - One-click printable Bonafide Certificate, Transfer Certificate (TC), and Student ID Card preview.
  - Basic internal Notice Board CRUD for office announcements.

## 4. Step 2 Verification Checklist
1. Mark daily attendance for a class/section and verify summary percentages update.
2. Create a fee structure, generate an invoice, collect a partial or full manual payment, and print the receipt.
3. Generate and preview a Bonafide Certificate and TC for an admitted student.
