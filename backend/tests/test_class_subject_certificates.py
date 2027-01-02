import uuid
import pytest
from pydantic import ValidationError
from app.modules.timetable.schemas import TimetableGenerate
from app.modules.timetable.service import generate_schedule
from app.modules.certificates.router import IssueCertificate


def payload(teacher=None, count=3):
    cid, sid, subject = [uuid.uuid4() for _ in range(3)]
    data = TimetableGenerate(
        academic_session_id=uuid.uuid4(),
        weekdays=[0, 1, 2],
        periods_per_day=2,
        start_time="09:00",
        period_duration=40,
        requirements=[
            dict(
                class_id=cid,
                section_id=sid,
                subject_id=subject,
                teacher_id=teacher,
                periods_per_week=count,
            )
        ],
    )
    return data, (cid, sid), subject


def test_class_teacher_occupies_first_period_each_day():
    teacher = uuid.uuid4()
    data, scope, subject = payload()
    slots = generate_schedule(
        data, [], {(subject, scope[0]): [teacher]}, {scope: teacher}
    )
    assert len(slots) == 3
    assert all(s["period_number"] == 1 and s["teacher_id"] == teacher for s in slots)
    assert {s["weekday"] for s in slots} == {0, 1, 2}


def test_insufficient_class_teacher_load_cannot_leave_first_period_empty():
    teacher = uuid.uuid4()
    data, scope, subject = payload(count=2)
    with pytest.raises(ValueError):
        generate_schedule(data, [], {(subject, scope[0]): [teacher]}, {scope: teacher})


def test_pinned_other_teacher_cannot_take_the_first_period():
    teacher = uuid.uuid4()
    data, scope, subject = payload(teacher)
    with pytest.raises(ValueError):
        generate_schedule(data, [], {}, {scope: uuid.uuid4()})


@pytest.mark.parametrize(
    "values",
    [
        dict(recipient_type="STUDENT", teacher_id=uuid.uuid4()),
        dict(recipient_type="TEACHER", teacher_id=uuid.uuid4(), certificate_type="TC"),
        dict(
            recipient_type="STUDENT", student_id=uuid.uuid4(), teacher_id=uuid.uuid4()
        ),
        dict(
            recipient_type="STUDENT",
            student_id=uuid.uuid4(),
            certificate_type="REPORT_CARD",
        ),
    ],
)
def test_invalid_certificate_request_is_rejected(values):
    with pytest.raises(ValidationError):
        IssueCertificate(request_id=uuid.uuid4(), **values)


@pytest.mark.parametrize(
    "role",
    [
        "GLOBAL_ADMIN",
        "OFFICE_CLERK",
        "ACADEMIC_CONTROLLER",
        "CLASS_TEACHER",
        "FEE_COLLECTOR",
        "VIEWER",
        "ROOT",
    ],
)
def test_document_generation_matrix(role):
    from app.core.permissions import can_issue_document

    permitted = {
        "ID_CARD": {"GLOBAL_ADMIN", "OFFICE_CLERK", "ACADEMIC_CONTROLLER"},
        "BONAFIDE": {"GLOBAL_ADMIN", "OFFICE_CLERK", "ACADEMIC_CONTROLLER"},
        "REPORT_CARD": {"GLOBAL_ADMIN", "ACADEMIC_CONTROLLER", "OFFICE_CLERK", "CLASS_TEACHER"},
        "TC": {"GLOBAL_ADMIN", "ACADEMIC_CONTROLLER", "OFFICE_CLERK"},
        "NO_DUES": {"GLOBAL_ADMIN", "ACADEMIC_CONTROLLER", "OFFICE_CLERK", "FEE_COLLECTOR"},
    }
    for kind, roles in permitted.items():
        assert can_issue_document(role, "STUDENT", kind) == (role in roles)
    for kind in ["ID_CARD", "BONAFIDE", "EMPLOYMENT_CERTIFICATE"]:
        assert can_issue_document(role, "TEACHER", kind) == (role in {"GLOBAL_ADMIN", "ACADEMIC_CONTROLLER", "OFFICE_CLERK"})


@pytest.mark.parametrize(
    "obtained,maximum,grade",
    [
        (90, 100, "A+"),
        (80, 100, "A"),
        (35, 50, "B+"),
        (60, 100, "B"),
        (50, 100, "C+"),
        (40, 100, "C"),
        (33, 100, "D"),
        (32, 100, "F"),
    ],
)
def test_report_grade_bands(obtained, maximum, grade):
    from app.modules.certificates.router import result_grade

    assert result_grade(obtained, maximum) == grade


def test_teacher_letters_require_matching_recipient_and_last_working_date():
    for kind in ["EXPERIENCE_LETTER", "RELIEVING_LETTER"]:
        with pytest.raises(ValidationError):
            IssueCertificate(
                request_id=uuid.uuid4(),
                recipient_type="STUDENT",
                student_id=uuid.uuid4(),
                certificate_type=kind,
            )
    with pytest.raises(ValidationError):
        IssueCertificate(
            request_id=uuid.uuid4(),
            recipient_type="TEACHER",
            teacher_id=uuid.uuid4(),
            certificate_type="RELIEVING_LETTER",
        )


def test_logo_is_validated_as_an_embedded_image():
    import base64
    from io import BytesIO
    from PIL import Image
    from app.modules.school_settings.schemas import SchoolProfileUpdate

    image = BytesIO()
    Image.new("RGB", (16, 16), "white").save(image, format="PNG")
    data = "data:image/png;base64," + base64.b64encode(image.getvalue()).decode()
    assert (
        SchoolProfileUpdate(
            name="School", school_code="rdhs", logo_data=data
        ).school_code
        == "RDHS"
    )
    for logo in [
        "https://example.com/logo.svg",
        "data:image/svg+xml;base64,PHN2Zy8+",
        "data:image/png;base64,bm90IGFuIGltYWdl",
    ]:
        with pytest.raises(ValidationError):
            SchoolProfileUpdate(name="School", logo_data=logo)


def test_no_dues_requires_current_date_and_teacher_clearance_confirmation():
    from datetime import date, timedelta

    with pytest.raises(ValidationError):
        IssueCertificate(
            request_id=uuid.uuid4(),
            recipient_type="TEACHER",
            teacher_id=uuid.uuid4(),
            certificate_type="NO_DUES",
        )
    with pytest.raises(ValidationError):
        IssueCertificate(
            request_id=uuid.uuid4(),
            recipient_type="STUDENT",
            student_id=uuid.uuid4(),
            certificate_type="NO_DUES",
            issue_date=date.today() - timedelta(days=1),
        )
    assert IssueCertificate(
        request_id=uuid.uuid4(),
        recipient_type="TEACHER",
        teacher_id=uuid.uuid4(),
        certificate_type="NO_DUES",
        clearance_confirmed=True,
    )
