import uuid
from sqlalchemy import select, func
from app.modules.certificates.models import Certificate


def receipt_snapshot(receipt, school_theme=None):
    theme = school_theme or {}
    return dict(
        template_version=3,
        recipient_type="STUDENT",
        certificate_type="FEE_RECEIPT",
        school_name=receipt["school_name"],
        school_code=receipt["school_code"],
        recipient_name=receipt["student_name"],
        recipient_code=receipt["admission_no"],
        session_name=receipt["session_name"],
        class_name=receipt["class_name"],
        section_name=receipt["section_name"],
        issued_on=receipt["paid_at"][:10],
        issued_by=receipt.get("issued_by", "School office"),
        school_logo=receipt.get("school_logo", theme.get("logo_data", "")),
        theme_color=receipt.get("theme_color", theme.get("primary", "#2563EB")),
        fee_receipt=receipt,
    )


async def save_receipt_certificate(db, user, school, payment, session_id, receipt):
    request_id = uuid.uuid5(payment.id, "fee-receipt-document")
    if await db.scalar(
        select(Certificate.id).where(
            Certificate.school_id == school.id, Certificate.request_id == request_id
        )
    ):
        return
    sequence = (
        await db.scalar(
            select(func.max(Certificate.sequence_no)).where(
                Certificate.school_id == school.id
            )
        )
        or 0
    ) + 1
    db.add(
        Certificate(
            school_id=school.id,
            academic_session_id=session_id,
            recipient_type="STUDENT",
            student_id=payment.student_id,
            certificate_type="FEE_RECEIPT",
            certificate_no=payment.receipt_no,
            purpose="Fee payment proof",
            snapshot_data=receipt_snapshot(receipt, school.theme_config),
            issued_by=getattr(user, "id", None),
            issued_at=payment.paid_at,
            sequence_no=sequence,
            request_id=request_id,
            request_data={"payment_id": str(payment.id)},
        )
    )
    await db.flush()
