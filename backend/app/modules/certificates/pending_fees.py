from decimal import Decimal
from app.modules.fees.calculations import money


def pending_fee_details(history, selected_session_id):
    selected = next(
        (
            row
            for row in history
            if row["academic_session_id"] == str(selected_session_id)
        ),
        None,
    )
    selected_start = selected["start_date"] if selected else ""
    sessions = []
    previous = Decimal("0")
    total = Decimal("0")
    for row in history:
        due = Decimal(row.get("enrollment_due", row["session_due"]))
        if due <= 0:
            continue
        is_previous = bool(selected_start and row["start_date"] < selected_start)
        if is_previous:
            previous += due
        if not is_previous:
            previous += Decimal(row.get("opening_due", "0"))
        total += due
        sessions.append(
            dict(
                session_name=row["session_name"],
                is_previous=is_previous,
                months=[
                    dict(month_key=m["key"], label=m["label"], due=m["due"])
                    for m in row["months"]
                    if Decimal(m["due"]) > 0
                ],
                other=([dict(name="Opening balance / previous school dues", due=row["opening_due"])] if Decimal(row.get("opening_due", "0")) > 0 else []) + [
                    dict(name=c["name"], due=c["due"])
                    for c in row["other"]
                    if Decimal(c["due"]) > 0
                ],
                total_due=money(due),
            )
        )
    return dict(
        code="NO_DUES_PENDING_FEES",
        message="Pending fees must be cleared before issuing this certificate.",
        student_name=history[0]["name"] if history else "",
        admission_no=history[0]["admission_no"] if history else "",
        selected_session_name=selected["session_name"] if selected else "",
        previous_due=money(previous),
        total_due=money(total),
        sessions=sessions,
    )
