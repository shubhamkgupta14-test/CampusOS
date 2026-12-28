import uuid
from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from app.modules.users.profile_schemas import EmploymentHistory
from app.modules.admissions.profile_schemas import PreviousSchool
from app.modules.users.eligibility import can_teach_class
from app.modules.timetable.swaps import swap_proposal


def test_history_years_are_validated_for_teachers_and_students():
    with pytest.raises(ValidationError):
        EmploymentHistory(school_name='Sample school', designation='Teacher', start_year=2020, end_year=2019)
    with pytest.raises(ValidationError):
        PreviousSchool(school_name='Sample school', start_year=2020, end_year=2019)
    assert PreviousSchool(school_name='Legacy school').start_year is None
    assert EmploymentHistory(school_name='Current school', designation='Teacher', start_year=2020).end_year is None


def fixture(repeating=False):
    class_a, class_b, teacher_a, teacher_b, subject_a, subject_b = [uuid.uuid4() for _ in range(6)]
    teachers = {identifier: SimpleNamespace(eligible_class_ids=[str(class_a), str(class_b)]) for identifier in [teacher_a, teacher_b]}
    days = [0, 1] if repeating else [0]
    def slot(grade, teacher, subject, day):
        return SimpleNamespace(id=uuid.uuid4(), class_id=grade, section_id=None, subject_id=subject, teacher_id=teacher, weekday=day, period_number=1, start_minute=540, end_minute=580)
    sources = [slot(class_a, teacher_a, subject_a, day) for day in days]
    targets = [slot(class_b, teacher_b, subject_b, day) for day in days]
    scope = SimpleNamespace(class_id=class_a, section_id=None, subject_id=subject_a, weekday=0)
    qualifications = {(teacher, subject) for teacher in teachers for subject in [subject_a, subject_b]}
    plans = {(grade, None): SimpleNamespace(configuration={'schedule_mode': 'DAILY' if repeating else 'WEEKLY', 'weekdays': [0, 1]}) for grade in [class_a, class_b]}
    return scope, teacher_b, sources, targets, teachers, qualifications, plans


def test_swap_changes_both_teachers_without_mutating_subjects_or_rows():
    args = fixture()
    changes = swap_proposal(*args)
    assert len(changes) == 2
    assert changes[0][1] == args[1] and changes[1][1] == args[2][0].teacher_id
    assert changes[1][2] == args[3][0].subject_id
    assert args[2][0].teacher_id != args[1]


def test_swap_enforces_class_eligibility_on_both_sides():
    args = fixture()
    args[4][args[1]].eligible_class_ids = [str(args[3][0].class_id)]
    with pytest.raises(HTTPException, match='eligible'):
        swap_proposal(*args)
    assert not can_teach_class(args[4][args[1]], args[0].class_id)


def test_swap_enforces_subject_qualification_on_the_destination_side():
    args = fixture()
    args[5].remove((args[2][0].teacher_id, args[3][0].subject_id))
    with pytest.raises(HTTPException, match='eligible'):
        swap_proposal(*args)


def test_swap_rejects_partial_time_overlap_and_mismatched_daily_patterns():
    args = fixture()
    args[3][0].end_minute = 600
    with pytest.raises(HTTPException, match='same start and end'):
        swap_proposal(*args)
    args = fixture(repeating=True)
    assert len(swap_proposal(*args)) == 4
    args[6][(args[3][0].class_id, None)].configuration['schedule_mode'] = 'WEEKLY'
    with pytest.raises(HTTPException, match='different days'):
        swap_proposal(*args)


def test_swap_rejects_free_period_and_third_lesson_conflicts():
    args = list(fixture())
    args[2] = []
    with pytest.raises(HTTPException, match='assigned teacher'):
        swap_proposal(*args)
    args = fixture()
    extra = SimpleNamespace(**vars(args[3][0]))
    extra.id, extra.teacher_id, extra.class_id = uuid.uuid4(), args[2][0].teacher_id, uuid.uuid4()
    args[3].append(extra)
    with pytest.raises(HTTPException, match='conflicts'):
        swap_proposal(*args)
