import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.modules.core_setup.dashboard import fee_summary
from app.modules.timetable import router as timetable


def test_dashboard_fees_scope_month_and_session_without_duplicating_previous_debt():
    rows = [
        dict(
            academic_session_id="current",
            total_collected="350.50",
            session_due="149.50",
            previous_due="100",
            months=[
                dict(key="2026-12", paid="150.50", due="49.50"),
                dict(key="2027-01", paid="0", due="100"),
            ],
        ),
        dict(
            academic_session_id="old",
            total_collected="900",
            session_due="100",
            months=[dict(key="2026-12", paid="900", due="100")],
        ),
    ]
    summary = fee_summary(rows, "current", "2026-12")
    assert summary == {
        "annual": {"collected": "350.50", "due": "149.50"},
        "monthly": {"collected": "150.50", "due": "49.50"},
    }
    assert fee_summary(rows, "current", "2028-01")["monthly"] == {
        "collected": "0.00",
        "due": "0.00",
    }
    assert fee_summary(rows, None, "2026-12")["annual"] == {
        "collected": "0.00",
        "due": "0.00",
    }


@pytest.mark.asyncio
async def test_cell_options_exclude_teachers_without_both_subject_and_class(
    monkeypatch,
):
    school_id, session_id, class_id, other_class, subject_id = [
        uuid.uuid4() for _ in range(5)
    ]
    valid, wrong_class, wrong_subject = [
        SimpleNamespace(
            id=uuid.uuid4(), full_name=name, eligible_class_ids=[str(eligible)]
        )
        for name, eligible in [
            ("Eligible teacher", class_id),
            ("Other class", other_class),
            ("Other subject", class_id),
        ]
    ]

    def result(rows):
        return SimpleNamespace(all=lambda: rows)

    db = SimpleNamespace(
        scalar=AsyncMock(return_value=subject_id),
        scalars=AsyncMock(
            side_effect=[result([valid, wrong_class, wrong_subject]), result([])]
        ),
        execute=AsyncMock(
            side_effect=[
                result([(valid.id, subject_id), (wrong_class.id, subject_id)]),
                result([(class_id, "5")]),
                result([]),
                result([(subject_id, "Math")]),
            ]
        ),
    )
    monkeypatch.setattr(
        timetable,
        "cell_context",
        AsyncMock(return_value=([0], dict(start_minute=540, end_minute=580), [], [])),
    )
    options = await timetable.available_teachers(
        db, SimpleNamespace(school_id=school_id), session_id, class_id, 0, 2, subject_id
    )
    assert [teacher["name"] for teacher in options["teachers"]] == ["Eligible teacher"]
    assert options["teachers"][0]["can_assign"] is True


def test_discounted_month_is_settled_but_chart_counts_cash_only():
    summary = fee_summary(
        [
            dict(
                academic_session_id="current",
                total_collected="145.00",
                session_due="0",
                months=[
                    dict(key="2027-01", paid="150.00", collected="145.00", due="0")
                ],
            )
        ],
        "current",
        "2027-01",
    )
    assert summary["monthly"]["collected"] == "145.00"
    assert summary["annual"]["collected"] == "145.00"
