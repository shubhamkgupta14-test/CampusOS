import uuid
from types import SimpleNamespace
from app.modules.users.eligibility import can_teach_class
from app.modules.timetable.schemas import TimetableGenerate
from app.modules.timetable.service import generate_schedule


def test_explicit_teaching_scope_does_not_grant_other_sections_or_sectionless_class():
    c, a, b = map(str, [uuid.uuid4(), uuid.uuid4(), uuid.uuid4()])
    teacher = SimpleNamespace(
        eligible_class_ids=[c],
        eligible_class_sections=[{"class_id": c, "section_id": a}],
    )
    assert can_teach_class(teacher, c, a)
    assert not can_teach_class(teacher, c, b)
    assert not can_teach_class(teacher, c, None)


def test_scheduler_selects_different_teachers_for_same_subject_in_two_sections():
    school_class, first, second, subject, one, two = [uuid.uuid4() for _ in range(6)]
    data = TimetableGenerate(
        academic_session_id=uuid.uuid4(),
        weekdays=[0],
        periods_per_day=1,
        start_time="09:00",
        period_duration=40,
        requirements=[
            dict(
                class_id=school_class,
                section_id=section,
                subject_id=subject,
                periods_per_week=1,
            )
            for section in [first, second]
        ],
    )
    slots = generate_schedule(
        data,
        [],
        {(subject, school_class, first): [one], (subject, school_class, second): [two]},
        {(school_class, first): one, (school_class, second): two},
    )
    assert {(slot["section_id"], slot["teacher_id"]) for slot in slots} == {
        (first, one),
        (second, two),
    }
