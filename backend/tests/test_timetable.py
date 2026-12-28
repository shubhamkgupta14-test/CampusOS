import uuid
from itertools import combinations
import pytest
from pydantic import ValidationError
from app.modules.timetable.schemas import TimetableGenerate
from app.modules.timetable.service import conflicts, generate_schedule, period_windows, schedule_configuration


def requirement(class_id=None, teacher=None, subject=None, section=None, count=3):
    return dict(class_id=class_id or uuid.uuid4(), section_id=section, subject_id=subject or uuid.uuid4(), teacher_id=teacher or uuid.uuid4(), periods_per_week=count)


def request(requirements, **values):
    return TimetableGenerate(academic_session_id=uuid.uuid4(), weekdays=[0, 1, 2], periods_per_day=3,
        start_time='09:00', period_duration=40, requirements=requirements, **values)


def test_generator_meets_teaching_load_without_teacher_or_class_conflicts():
    teacher = uuid.uuid4()
    class_one, class_two = uuid.uuid4(), uuid.uuid4()
    loads = [requirement(class_one, teacher, count=5), requirement(class_two, teacher, count=4), requirement(class_one, count=4)]
    slots = generate_schedule(request(loads), [])
    assert len(slots) == 13
    assert not any(conflicts(a, b) for a, b in combinations(slots, 2))
    for load in loads:
        assert sum(slot['subject_id'] == load['subject_id'] for slot in slots) == load['periods_per_week']


def test_existing_teacher_intervals_are_respected_even_with_different_period_numbers():
    teacher = uuid.uuid4()
    old = dict(class_id=uuid.uuid4(), section_id=None, teacher_id=teacher, subject_id=uuid.uuid4(), weekday=0, period_number=8, start_minute=550, end_minute=570)
    slots = generate_schedule(request([requirement(teacher=teacher, count=8)]), [old])
    assert len(slots) == 8 and not any(conflicts(slot, old) for slot in slots)


def test_parallel_sections_can_share_time_with_different_teachers():
    class_id = uuid.uuid4()
    loads = [requirement(class_id, section=uuid.uuid4(), count=9), requirement(class_id, section=uuid.uuid4(), count=9)]
    slots = generate_schedule(request(loads), [])
    assert len(slots) == 18 and not any(conflicts(a, b) for a, b in combinations(slots, 2))


def test_whole_class_period_conflicts_with_every_section():
    class_id = uuid.uuid4()
    old = dict(class_id=class_id, section_id=None, teacher_id=uuid.uuid4(), weekday=0, period_number=1, start_minute=540, end_minute=580)
    slots = generate_schedule(request([requirement(class_id, section=uuid.uuid4(), count=8)]), [old])
    assert not any(conflicts(slot, old) for slot in slots)


def test_impossible_workload_is_rejected_without_mutating_existing_schedule():
    old = dict(class_id=uuid.uuid4(), section_id=None, teacher_id=uuid.uuid4(), weekday=0, start_minute=540, end_minute=580)
    existing = [old.copy()]
    with pytest.raises(ValueError, match='No conflict-free'):
        generate_schedule(request([requirement(count=10)]), existing)
    assert existing == [old]


def test_invalid_days_and_school_day_duration_are_rejected():
    data = request([requirement()]).model_dump()
    for changes in [{'weekdays': [0, 0]}, {'weekdays': [8]}, {'start_time': '23:30'}, {'period_duration': 0}, {'start_time': '09:00:30'}]:
        with pytest.raises(ValidationError):
            TimetableGenerate(**{**data, **changes})


def test_duplicate_subject_and_mixed_whole_class_section_loads_are_rejected():
    load = requirement()
    with pytest.raises(ValidationError):
        request([load, load])
    with pytest.raises(ValidationError):
        request([load, requirement(load['class_id'], section=uuid.uuid4())])


def test_daily_pattern_repeats_subjects_and_teachers_without_overlap():
    teacher = uuid.uuid4()
    payload = request([requirement(teacher=teacher, count=3), requirement(teacher=teacher, count=3)], schedule_mode='DAILY')
    slots = generate_schedule(payload, [])
    assert len(slots) == 6 and not any(conflicts(a, b) for a, b in combinations(slots, 2))
    for class_id in {slot['class_id'] for slot in slots}:
        patterns = {tuple((slot['period_number'], slot['subject_id'], slot['teacher_id']) for slot in slots if slot['class_id'] == class_id and slot['weekday'] == day) for day in payload.weekdays}
        assert len(patterns) == 1


def test_lunch_shifts_later_lessons_and_cannot_be_scheduled_over():
    payload = request([requirement(count=9)], lunch_after_period=1, lunch_duration=30)
    windows = period_windows(schedule_configuration(payload))
    assert windows[0] == dict(period_number=1, start_minute=540, end_minute=580)
    assert windows[1] == dict(period_number=2, start_minute=610, end_minute=650)
    slots = generate_schedule(payload, [])
    assert all(slot['end_minute'] <= 580 or slot['start_minute'] >= 610 for slot in slots)


def test_automatic_teacher_assignment_uses_qualified_pool_and_avoids_busy_teacher():
    load = requirement(count=9)
    teacher_one, teacher_two = uuid.uuid4(), uuid.uuid4()
    load['teacher_id'] = None
    old = dict(class_id=uuid.uuid4(), section_id=None, teacher_id=teacher_one, weekday=0, start_minute=540, end_minute=580)
    slots = generate_schedule(request([load]), [old], {load['subject_id']: [teacher_one, teacher_two]})
    assert len(slots) == 9 and not any(conflicts(slot, old) for slot in slots)
    assert {slot['teacher_id'] for slot in slots} <= {teacher_one, teacher_two}


def test_daily_load_and_lunch_configuration_must_be_consistent():
    with pytest.raises(ValidationError):
        request([requirement(count=4)], schedule_mode='DAILY')
    for changes in [dict(lunch_after_period=1), dict(lunch_duration=30), dict(lunch_after_period=3, lunch_duration=30)]:
        with pytest.raises(ValidationError):
            request([requirement()], **changes)
