import uuid
from collections import defaultdict
from datetime import datetime, UTC
from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy import select, func
from app.modules.admissions.models import Student
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section
from app.modules.enrollments.models import StudentEnrollment
from app.modules.fees.models import FeeComponent, FeePayment, FeePaymentAllocation
from app.modules.fees.calculations import ZERO, money, session_months, fifo_allocate
from app.modules.root.models import School


async def ledgers(db, school_id, student_ids=None):
    query = (
        select(StudentEnrollment, Student, AcademicSession, SchoolClass, Section)
        .join(Student, Student.id == StudentEnrollment.student_id)
        .join(
            AcademicSession, AcademicSession.id == StudentEnrollment.academic_session_id
        )
        .join(SchoolClass, SchoolClass.id == StudentEnrollment.class_id)
        .outerjoin(Section, Section.id == StudentEnrollment.section_id)
        .where(StudentEnrollment.school_id == school_id, Student.school_id == school_id)
        .order_by(AcademicSession.start_date, Student.full_name)
    )
    if student_ids is not None:
        query = query.where(Student.id.in_(student_ids))
    records = (await db.execute(query)).all()
    if not records:
        return []
    components = (
        await db.scalars(
            select(FeeComponent).where(FeeComponent.school_id == school_id)
        )
    ).all()
    structures = defaultdict(list)
    for component in components:
        structures[(component.academic_session_id, component.class_id)].append(
            component
        )
    allocations = (
        await db.execute(
            select(
                FeePayment.enrollment_id,
                FeePaymentAllocation.component_id,
                FeePaymentAllocation.month_key,
                FeePaymentAllocation.amount,
                FeePaymentAllocation.discount_amount,
            )
            .join(
                FeePaymentAllocation, FeePaymentAllocation.payment_id == FeePayment.id
            )
            .where(
                FeePayment.school_id == school_id,
                FeePaymentAllocation.school_id == school_id,
                FeePayment.enrollment_id.in_([e.id for e, *_ in records]),
            )
        )
    ).all()
    paid = defaultdict(lambda: ZERO)
    totals = defaultdict(lambda: ZERO)
    discounts = defaultdict(lambda: ZERO)
    cash_paid = defaultdict(lambda: ZERO)
    for enrollment_id, component_id, month_key, amount, discount in allocations:
        paid[(enrollment_id, component_id, month_key)] += amount + discount
        discounts[enrollment_id] += discount
        totals[enrollment_id] += amount
        cash_paid[(enrollment_id, component_id, month_key)] += amount
    result = []
    for enrollment, student, session, school_class, section in records:
        fees = structures[(session.id, school_class.id)]
        monthly = next((c for c in fees if c.kind == "MONTHLY"), None)
        try:
            months = session_months(session.start_date, session.end_date)
        except ValueError:
            months = []
        cells = []
        for month in months:
            charge = monthly.amount if monthly else ZERO
            collected = (
                paid[(enrollment.id, monthly.id, month["key"])] if monthly else ZERO
            )
            cells.append(
                {
                    **month,
                    "charge": money(charge),
                    "paid": money(collected),
                    "collected": money(
                        cash_paid[(enrollment.id, monthly.id, month["key"])]
                    )
                    if monthly
                    else "0.00",
                    "due": money(max(ZERO, charge - collected)),
                }
            )
        other = []
        for component in sorted(
            (c for c in fees if c.kind == "OTHER"), key=lambda c: c.name.casefold()
        ):
            collected = paid[(enrollment.id, component.id, None)]
            other.append(
                {
                    "id": str(component.id),
                    "name": component.name,
                    "charge": money(component.amount),
                    "paid": money(collected),
                    "due": money(max(ZERO, component.amount - collected)),
                }
            )
        session_fees = sum((Decimal(m["charge"]) for m in cells), ZERO) + sum(
            (Decimal(c["charge"]) for c in other), ZERO
        )
        opening_balance = getattr(enrollment, "opening_balance", ZERO) or ZERO
        opening_settled = paid[(enrollment.id, None, None)]
        opening_due = max(ZERO, opening_balance - opening_settled)
        session_due = max(
            ZERO, session_fees - totals[enrollment.id] - discounts[enrollment.id] + opening_settled
        )
        previous_due = sum(
            (
                Decimal(row["session_due"]) + Decimal(row.get("opening_due", "0"))
                for row in result
                if row["student_id"] == str(student.id)
                and row["start_date"] < session.start_date.isoformat()
            ),
            ZERO,
        )
        result.append(
            {
                "enrollment_id": str(enrollment.id),
                "student_id": str(student.id),
                "admission_no": student.admission_no,
                "name": student.full_name,
                "academic_session_id": str(session.id),
                "session_name": session.name,
                "start_date": session.start_date.isoformat(),
                "class_id": str(school_class.id),
                "class_name": school_class.name,
                "section_id": str(section.id) if section else None,
                "section_name": section.name if section else "-",
                "previous_due": money(previous_due + opening_due),
                "opening_balance": money(opening_balance),
                "opening_due": money(opening_due),
                "enrollment_due": money(session_due + opening_due),
                "session_fees": money(session_fees),
                "total_collected": money(totals[enrollment.id]),
                "total_discount": money(discounts[enrollment.id]),
                "session_due": money(session_due),
                "due": money(previous_due + opening_due + session_due),
                "monthly_component_id": str(monthly.id) if monthly else None,
                "monthly_component_name": monthly.name if monthly else None,
                "monthly_amount": money(monthly.amount) if monthly else "0.00",
                "configured": bool(fees),
                "months": cells,
                "other": other,
            }
        )
    return result


def allocation_preview(payload, ledger):
    monthly_lines = fifo_allocate(payload.tuition_amount, ledger["months"])
    lines = [
        {
            "component_id": ledger["monthly_component_id"],
            "name": ledger.get("monthly_component_name") or "Monthly tuition",
            "kind": "MONTHLY",
            **line,
        }
        for line in monthly_lines
    ]
    opening_amount = getattr(payload, "opening_amount", ZERO)
    if opening_amount > Decimal(ledger.get("opening_due", "0")):
        raise ValueError("Amount exceeds the outstanding opening balance")
    if opening_amount > ZERO:
        lines.insert(0, {"component_id": None, "name": "Opening balance", "kind": "OPENING", "month_key": None, "label": "Previous school dues", "amount": money(opening_amount)})
    available = {item["id"]: item for item in ledger["other"]}
    for requested in sorted(payload.other, key=lambda item: str(item.component_id)):
        item = available.get(str(requested.component_id))
        if not item:
            raise ValueError(
                "An Other component does not belong to this enrollment’s fee structure"
            )
        if requested.amount > Decimal(item["due"]):
            raise ValueError(f"Amount exceeds outstanding {item['name']} fees")
        lines.append(
            {
                "component_id": item["id"],
                "name": item["name"],
                "kind": "OTHER",
                "month_key": None,
                "label": item["name"],
                "amount": money(requested.amount),
            }
        )
    gross = sum((Decimal(line["amount"]) for line in lines), ZERO)
    discount = payload.discount_amount
    if discount < ZERO or discount > gross:
        raise ValueError("Discount cannot exceed the selected fees")
    if discount > ZERO and len(payload.discount_reason.strip()) < 3:
        raise ValueError("Provide a reason for the discount")
    remaining = discount
    for line in reversed(lines):
        settled = Decimal(line["amount"])
        waived = min(remaining, settled)
        line.update(
            settled_amount=money(settled),
            discount_amount=money(waived),
            amount=money(settled - waived),
        )
        remaining -= waived
    return {
        "lines": lines,
        "gross_total": money(gross),
        "discount_amount": money(discount),
        "discount_reason": payload.discount_reason,
        "total": money(gross - discount),
    }


def request_data(payload):
    return {
        **({"opening_amount": money(payload.opening_amount)} if getattr(payload, "opening_amount", ZERO) else {}),
        "enrollment_id": str(payload.enrollment_id),
        "tuition_amount": money(payload.tuition_amount),
        "other": sorted(
            [
                {"component_id": str(item.component_id), "amount": money(item.amount)}
                for item in payload.other
            ],
            key=lambda item: item["component_id"],
        ),
        "mode": payload.mode,
        "reference_no": payload.reference_no or None,
        "discount_amount": money(payload.discount_amount),
        "discount_reason": payload.discount_reason,
    }


async def receipt(db, school_id, payment_id):
    payment = await db.scalar(
        select(FeePayment).where(
            FeePayment.school_id == school_id, FeePayment.id == payment_id
        )
    )
    if not payment:
        raise HTTPException(404, "Receipt not found")
    return {
        "id": str(payment.id),
        "receipt_no": payment.receipt_no,
        "paid_at": payment.paid_at.isoformat(),
        "amount": money(payment.amount),
        "mode": payment.mode,
        "reference_no": payment.reference_no,
        **payment.snapshot,
    }


async def collect(db, user, payload, *, commit=True):
    school = await db.scalar(
        select(School).where(School.id == user.school_id).with_for_update()
    )
    previous = await db.scalar(
        select(FeePayment).where(
            FeePayment.school_id == user.school_id,
            FeePayment.request_id == payload.request_id,
        )
    )
    if previous:
        if {
            **previous.request_data,
            "discount_amount": previous.request_data.get("discount_amount", "0.00"),
            "discount_reason": previous.request_data.get("discount_reason", ""),
        } != request_data(payload):
            raise HTTPException(
                409, "This payment request was already used with different details"
            )
        return await receipt(db, user.school_id, previous.id)
    enrollment = await db.scalar(
        select(StudentEnrollment)
        .where(
            StudentEnrollment.school_id == user.school_id,
            StudentEnrollment.id == payload.enrollment_id,
        )
        .with_for_update()
    )
    if not enrollment:
        raise HTTPException(404, "Student enrollment not found")
    ledger = next(
        row
        for row in await ledgers(db, user.school_id, [enrollment.student_id])
        if row["enrollment_id"] == str(enrollment.id)
    )
    try:
        preview = allocation_preview(payload, ledger)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    sequence = (
        await db.scalar(
            select(func.max(FeePayment.receipt_sequence)).where(
                FeePayment.school_id == user.school_id
            )
        )
        or 0
    ) + 1
    snapshot = {
        "school_name": school.name,
        "school_code": school.school_code,
        "student_id": str(enrollment.student_id),
        "admission_no": ledger["admission_no"],
        "student_name": ledger["name"],
        "session_name": ledger["session_name"],
        "class_name": ledger["class_name"],
        "section_name": ledger["section_name"],
        "lines": preview["lines"],
        "gross_total": preview["gross_total"],
        "discount_amount": preview["discount_amount"],
        "discount_reason": preview["discount_reason"],
        "school_logo": school.theme_config.get("logo_data", ""),
        "theme_color": school.theme_config.get("primary", "#2563EB"),
        "issued_by": getattr(user, "full_name", "School office"),
    }
    payment = FeePayment(
        school_id=user.school_id,
        student_id=enrollment.student_id,
        enrollment_id=enrollment.id,
        request_id=payload.request_id,
        request_data=request_data(payload),
        amount=Decimal(preview["total"]),
        discount_amount=payload.discount_amount,
        discount_reason=payload.discount_reason,
        mode=payload.mode,
        reference_no=payload.reference_no or None,
        receipt_sequence=sequence,
        receipt_no=f"{school.school_code}-R-{datetime.now(UTC).year}-{sequence:06d}",
        snapshot=snapshot,
        collected_by=getattr(user, "id", None),
    )
    db.add(payment)
    await db.flush()
    db.add_all(
        FeePaymentAllocation(
            school_id=user.school_id,
            payment_id=payment.id,
            component_id=uuid.UUID(line["component_id"]) if line["component_id"] else None,
            month_key=line["month_key"],
            amount=Decimal(line["amount"]),
            discount_amount=Decimal(line["discount_amount"]),
        )
        for line in preview["lines"]
    )
    await db.flush()
    from app.modules.certificates.receipts import save_receipt_certificate

    await save_receipt_certificate(
        db,
        user,
        school,
        payment,
        enrollment.academic_session_id,
        await receipt(db, user.school_id, payment.id),
    )
    if commit:
        await db.commit()
    else:
        await db.flush()
    return await receipt(db, user.school_id, payment.id)
