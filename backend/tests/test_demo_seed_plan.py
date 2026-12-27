"""Validate synthetic seed fixtures entirely in memory; never seed a database."""
from collections import Counter
from datetime import date
import pytest
from app.seed_demo import build_plan
from app.core.human_id import valid_human_id

@pytest.fixture(scope='module')
def plan():
    return build_plan(2026, today=date(2026, 12, 27))

def test_monthly_sessions_and_empty_upcoming_session(plan):
    assert [(s.start_date, s.end_date) for s in plan.sessions] == [
        (date(2026, 10, 1), date(2026, 10, 31)),
        (date(2026, 11, 1), date(2026, 11, 30)),
        (date(2026, 12, 1), date(2026, 12, 31)),
        (date(2027, 1, 1), date(2027, 1, 31)),
    ]
    assert [s.name for s in plan.sessions if s.is_active] == ['December 2026']
    assert all(e.academic_session_id != plan.sessions[3].id for e in plan.enrollments)

def test_unique_placements_rolls_and_permanent_student_ids(plan):
    assert len(plan.students) == 132
    assert len(plan.enrollments) == 396
    assert len({(e.student_id, e.academic_session_id) for e in plan.enrollments}) == len(plan.enrollments)
    assert len({(e.academic_session_id, e.class_id, e.section_id, e.roll_no) for e in plan.enrollments}) == len(plan.enrollments)
    assert set(Counter(e.student_id for e in plan.enrollments).values()) == {3}
    assert all(valid_human_id(s.admission_no) for s in plan.students)
    assert all(valid_human_id(t.employee_code) for t in plan.teachers)
    assert any(e.section_id is None for e in plan.enrollments)

def test_admission_coverage_and_rollover_history(plan):
    stages = Counter(a.status for a in plan.admissions)
    assert stages == {'ENROLLED': 132, 'ENQUIRY': 5, 'APPLIED': 5, 'APPROVED': 5, 'REJECTED': 5}
    assert len(plan.admission_links) == 132
    assert len(plan.promotions) == 264
    assert all(p.to_session_id != plan.sessions[3].id for p in plan.promotions)
    enrollment_ids = {e.id for e in plan.enrollments}
    assert all(p.source_enrollment_id in enrollment_ids and p.target_enrollment_id in enrollment_ids for p in plan.promotions)
    december_ids = {e.id for e in plan.enrollments if e.academic_session_id == plan.sessions[2].id}
    assert not december_ids.intersection(p.source_enrollment_id for p in plan.promotions)

def test_attendance_has_no_future_or_weekend_records(plan):
    assert len(plan.attendance) > 5000
    assert all(a.attendance_date <= date(2026, 12, 27) and a.attendance_date.weekday() < 5 for a in plan.attendance)
    assert {a.status.value for a in plan.attendance} == {'PRESENT', 'ABSENT', 'LATE', 'HALFDAY'}
    assert len({(a.student_id, a.attendance_date) for a in plan.attendance}) == len(plan.attendance)
    groups = {(e.student_id, e.academic_session_id): (e.class_id, e.section_id) for e in plan.enrollments}
    assert all(groups[(a.student_id, a.academic_session_id)] == (a.class_id, a.section_id) for a in plan.attendance)

def test_plan_is_deterministic_and_separate_school_codes_are_isolated(plan):
    other = build_plan(2026, school_code='DEMO-OTHER', students_per_section=2, today=date(2026, 9, 1))
    assert not other.attendance
    assert plan.school.id != other.school.id
    assert not {s.id for s in plan.students}.intersection(s.id for s in other.students)
    repeat = build_plan(2026, today=date(2026, 9, 1))
    assert [s.id for s in repeat.students] == [s.id for s in plan.students]

@pytest.mark.parametrize('year,count', [(1999, 8), (2100, 8), (2026, 0), (2026, 31)])
def test_invalid_parameters_rejected_before_database_access(year, count):
    with pytest.raises(ValueError):
        build_plan(year, students_per_section=count)
