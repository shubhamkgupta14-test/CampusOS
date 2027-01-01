from app.modules.certificates.pending_fees import pending_fee_details


def test_pending_summary_excludes_paid_lines_and_never_counts_previous_debt_twice():
    history = [
        dict(
            academic_session_id="old-one",
            session_name="2024-25",
            start_date="2024-07-01",
            name="Student",
            admission_no="TEST-S-1",
            session_due="40.00",
            previous_due="0.00",
            months=[
                dict(key="2024-07", label="Jul", due="0.00"),
                dict(key="2024-08", label="Aug", due="40.00"),
            ],
            other=[dict(name="Books", due="0.00")],
        ),
        dict(
            academic_session_id="old-two",
            session_name="2025-26",
            start_date="2025-07-01",
            name="Student",
            admission_no="TEST-S-1",
            session_due="60.00",
            previous_due="40.00",
            months=[dict(key="2025-09", label="Sep", due="50.00")],
            other=[dict(name="Exam", due="10.00")],
        ),
        dict(
            academic_session_id="current",
            session_name="2026-27",
            start_date="2026-07-01",
            name="Student",
            admission_no="TEST-S-1",
            session_due="25.00",
            previous_due="100.00",
            months=[dict(key="2026-07", label="Jul", due="5.00")],
            other=[dict(name="Books", due="20.00")],
        ),
        dict(
            academic_session_id="clear",
            session_name="2023-24",
            start_date="2023-07-01",
            name="Student",
            admission_no="TEST-S-1",
            session_due="0.00",
            previous_due="0.00",
            months=[],
            other=[],
        ),
    ]
    result = pending_fee_details(history, "current")
    assert result["code"] == "NO_DUES_PENDING_FEES"
    assert result["previous_due"] == "100.00" and result["total_due"] == "125.00"
    assert len(result["sessions"]) == 3
    assert result["sessions"][0]["months"] == [
        dict(month_key="2024-08", label="Aug", due="40.00")
    ]
    assert result["sessions"][0]["other"] == []
    assert [s["is_previous"] for s in result["sessions"]] == [True, True, False]


def test_cleared_history_has_no_pending_lines():
    assert pending_fee_details([], None)["total_due"] == "0.00"
