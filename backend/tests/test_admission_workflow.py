from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
import asyncio
import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from app.modules.admissions.applications import (
    transition,
    Transition,
    enroll,
    FinalEnrollment,
)


@pytest.mark.parametrize(
    "current,target",
    [("PENDING", "APPROVED"), ("PENDING", "REJECTED"), ("APPROVED", "REJECTED")],
)
def test_allowed_admission_transitions(current, target):
    item = SimpleNamespace(status=current)
    db = AsyncMock()
    with patch(
        "app.modules.admissions.applications.get_application",
        AsyncMock(return_value=item),
    ):
        result = asyncio.run(
            transition("id", Transition(status=target), db, SimpleNamespace())
        )
    assert result.status == target
    db.commit.assert_awaited_once()


@pytest.mark.parametrize("status", ["FINAL_ENROLLED", "REJECTED"])
def test_completed_and_rejected_admissions_are_locked(status):
    with patch(
        "app.modules.admissions.applications.get_application",
        AsyncMock(return_value=SimpleNamespace(status=status, student_id=None)),
    ):
        with pytest.raises(HTTPException) as error:
            asyncio.run(
                transition(
                    "id", Transition(status="APPROVED"), AsyncMock(), SimpleNamespace()
                )
            )
        assert error.value.status_code == 409


@pytest.mark.parametrize(
    "status", ["ENQUIRY", "APPLIED", "ENROLLED", "PENDING", "FINAL_ENROLLED"]
)
def test_no_legacy_or_direct_final_status_transition(status):
    with pytest.raises(ValidationError):
        Transition(status=status)


def test_enrollment_cannot_create_twice_or_skip_approval():
    for status, student_id in [("PENDING", None), ("FINAL_ENROLLED", "existing")]:
        with patch(
            "app.modules.admissions.applications.get_application",
            AsyncMock(
                return_value=SimpleNamespace(status=status, student_id=student_id)
            ),
        ):
            with pytest.raises(HTTPException) as error:
                asyncio.run(enroll("id", None, AsyncMock(), SimpleNamespace()))
            assert error.value.status_code == 409


def test_final_enrollment_only_requires_placement():
    import uuid

    value = FinalEnrollment(
        academic_session_id=uuid.uuid4(), class_id=uuid.uuid4(), roll_no=1
    )
    assert value.section_id is None
