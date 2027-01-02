import uuid
from decimal import Decimal
import pytest
from app.modules.fees.schemas import CollectionInput
from app.modules.fees.service import allocation_preview, request_data
from app.modules.certificates.pending_fees import pending_fee_details


def test_opening_dues_collect_independently_and_keep_decimal_allocations():
    payload = CollectionInput(
        request_id=uuid.uuid4(),
        enrollment_id=uuid.uuid4(),
        opening_amount="250.25",
        discount_amount="0.25",
        discount_reason="Small balance",
    )
    ledger = {
        "months": [],
        "other": [],
        "monthly_component_id": None,
        "opening_due": "500.25",
    }
    preview = allocation_preview(payload, ledger)
    assert preview["total"] == "250.00" and preview["lines"][0]["kind"] == "OPENING"
    assert preview["lines"][0]["component_id"] is None
    assert Decimal(preview["lines"][0]["amount"]) + Decimal(
        preview["lines"][0]["discount_amount"]
    ) == Decimal("250.25")
    assert request_data(payload)["opening_amount"] == "250.25"
    ledger["opening_due"] = "100"
    with pytest.raises(ValueError, match="opening balance"):
        allocation_preview(payload, ledger)


def test_pending_no_dues_includes_opening_balance_without_double_counting():
    session = uuid.uuid4()
    history = [
        {
            "academic_session_id": str(session),
            "session_name": "2026-27",
            "start_date": "2026-07-01",
            "name": "Student One",
            "admission_no": "LEGACY-S-1",
            "opening_due": "500",
            "session_due": "100",
            "enrollment_due": "600",
            "months": [{"key": "2026-07", "label": "Jul", "due": "100"}],
            "other": [],
        }
    ]
    result = pending_fee_details(history, session)
    assert result["total_due"] == "600.00" and result["previous_due"] == "500.00"
    assert result["sessions"][0]["other"] == [
        {"name": "Opening balance / previous school dues", "due": "500"}
    ]
