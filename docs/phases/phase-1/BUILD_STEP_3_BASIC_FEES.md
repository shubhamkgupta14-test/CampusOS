# Phase 1 — Build Step 3: Basic Fees Manager

## Scope

Global Admin operates `/fees` (Fee Register) and `/fees/structures`. The `fees` vertical slice is authorized by the existing `FEES_BASIC` school module included in Basic, Growth and Full bundles. Every API checks the role, school and enabled module. Root has no school collection access.

## Data model

- `fee_components`: school, academic session, class, name, kind (`MONTHLY` or `OTHER`), positive INR amount (`NUMERIC(12,2)`). One monthly tuition component per class/session; multiple named Other components such as Exam, Books and Sports.
- `fee_payments`: permanent student and enrollment references, positive amount, manual mode, optional reference, collector, paid timestamp, school-scoped receipt sequence/number, unique request ID and original request, immutable receipt snapshot.
- `fee_payment_allocations`: school, payment, component, optional calendar month key (`YYYY-MM`), positive amount. Monthly allocations carry a month; Other allocations do not.
- All three tables include non-null cascading school IDs. Financial references prevent permanent student/enrollment/component deletion when payments exist. Deleting a school still removes its tenant records together.
- Migration: `20261227_0011`. Money is exact decimal in Python/PostgreSQL and integer paise in browser calculations; API amounts are two-decimal strings.

## Fee rules

- Every student enrolled in a class/session owes its configured fee structure. There is no prorating, exemption, discount, refund, gateway or accounting integration in this build.
- Monthly charges follow the session's actual calendar months, up to 12 months. A Jul–Jun session has 12 charges. October-only demo sessions have one October charge; out-of-session register columns show `-`.
- Other components are one-time session charges for every enrolled student in that class. The collector selects which outstanding components to pay, allowing partial amounts.
- Tuition allocates FIFO across the selected session's oldest unpaid months. At ₹150/month, ₹500 allocates Jul ₹150, Aug ₹150, Sep ₹150, Oct ₹50. The next ₹100 completes October. Already paid months are skipped.
- Reject overpayments, invalid precision/non-finite or negative amounts, foreign components and duplicate Other selections. No silent credits or discarded excess.
- Previous Due sums outstanding balances from earlier-starting session enrollments. Session Fees and Total Collected refer only to the selected session. Register Due = Previous Due + Session Fees − Total Collected. Previous debt is not copied into a second charge; select the earlier session in Collect Fees to pay it.
- Structures are locked once any student in that class/session has a payment. Session dates and a paid enrollment's class cannot then change. Receipt snapshots preserve names, class/session labels, mode, reference and allocation lines even when identity labels are later edited.

## Collection and receipts

- Look up an exact student admission ID within the school (case-insensitive).
- All-session ledger and existing receipts are visible. Default collection scope is the selected/active session; choose any earlier enrollment to settle its due.
- Enter a monthly tuition amount and optionally select Other components/partial amounts. The live preview displays month allocations and combined payment total.
- Server recomputes authoritative balances/allocations under the same school lock used by enrollment/placement edits. Payment, receipt and all allocation lines commit in one transaction.
- Client request UUID is retained across failed retries. Identical retries return the same receipt; reusing the UUID with different details returns 409. Receipt sequence is serialized per school. Concurrent requests cannot overpay a month/component.
- The receipt modal supports browser Print / Save PDF and isolates receipt content from the rest of the app. Payment mutation/deletion and refunds are not exposed.

## Fee Register UI

- Default active, unexpired session; session/class/section/balance filters, search, natural name/ID sorting or highest-due sorting, filtered totals and clear controls.
- Horizontally scrolling table with sticky ID/Name columns and header.
- Columns: ID | Name | Class Section | Previous Due | Session Fees | Total Collected | Due | Jul | Aug | Sep | Oct | Nov | Dec | Jan | Feb | Mar | Apr | May | Jun | Other.
- Month cells show paid/charged amounts with `tabular-nums`; emerald = paid, amber = partial, rose = due. Components outside session dates show `-`.
- Row click opens a centered history/collection modal. Fee structure edit confirmation occurs on Save; deletion requires confirmation. Routine API errors use shared toasts.
- Admissions has a Fees structure button. Its centered modal fixes the active unexpired session and lets the office select a class. A printable school-branded document lists all Monthly/Other components, rates, frequency, actual session month schedule and total session fees. Print / Save PDF prints only the selected fee sheet. Unconfigured classes cannot print a misleading zero-fee sheet. This view is read-only and reuses the existing fee component/settings endpoints.

## Endpoints (`/api/v1/school/fees`)

| Method | Path | Purpose |
| --- | --- | --- |
| GET/POST | `/components` | List/create structures; GET accepts optional academic_session_id. |
| PUT/DELETE | `/components/{id}` | Edit/delete unpaid structures. |
| GET | `/register?academic_session_id=...` | Register with month/Other allocations and prior balances. |
| GET | `/lookup?admission_no=...` | Exact student ID lookup, all-session ledger and receipt list. |
| GET | `/students/{id}` | Same ledger by permanent student UUID. |
| POST | `/preview` | Authoritative allocation preview without saving. |
| POST | `/payments` | Atomic manual collection, idempotent by request_id. |
| GET | `/receipts/{id}` | Immutable printable receipt data. |

POST preview/payments accepts request_id, enrollment_id, tuition_amount, other (`component_id`, `amount`), mode (`CASH`, `UPI_MANUAL`, `BANK_TRANSFER`, `CHEQUE`) and optional reference_no.

## Verify

From `backend`:

```powershell
python -m alembic upgrade head
python -m pytest -q
python -m scripts.verify_fees
```

The verification script uses isolated tenants and removes them afterwards. It checks FIFO/partials, Other allocations, prior debt settlement, total conservation, overpayment/invalid-component rejection, concurrent idempotency, duplicate request handling, structure/session/student protection, receipt snapshot preservation and tenant isolation. No demo seed runs automatically.

Fee structures page: class/session group headers replace repeated Session/Class columns; Type uses the shared compact badge. Page and class-header Print buttons reuse FeeStructureModal with optional `sessionId` and `initialClassId`, supporting historical sessions as well as the active session. Admissions retains its active-session default.
