from collections import Counter
from datetime import date
from decimal import Decimal
from app.seed_academic_demo import build_academic_plan, fee_fixture, student_records_fixture
from app.core.human_id import valid_human_id
from app.modules.admissions.profile_schemas import EnrollmentProfile
from app.modules.timetable.service import conflicts
from itertools import combinations
from app.modules.users.profile_schemas import TeacherProfileFields
from app.modules.users.eligibility import can_teach_class

def test_annual_sessions_class_sections_and_capacity():
    plan = build_academic_plan(today=date(2026, 12, 27))
    assert [(s.name, s.start_date, s.end_date, s.is_active) for s in plan.sessions] == [('2025-26', date(2025, 7, 1), date(2026, 6, 30), False), ('2026-27', date(2026, 7, 1), date(2027, 6, 30), True)]
    assert [c.name for c in plan.classes] == ['5', '6', '7']
    assert plan.school.school_code == 'RDHS' and plan.school.name == 'R D H S School'
    assert all(t.email.endswith('@rdhs.com') for t in plan.teachers)
    assert len(plan.sections) == 6 and {s.name for s in plan.sections} == {'A', 'B'}
    groups = Counter((e.academic_session_id, e.class_id, e.section_id) for e in plan.enrollments)
    assert len(groups) == 12 and set(groups.values()) == {6}
    assert len(plan.students) == 48 and len(plan.enrollments) == 72
    assert Counter(p.action for p in plan.promotions) == {'PROMOTE': 24, 'PASS_OUT': 12}
    assert all(valid_human_id(s.admission_no) for s in plan.students)
    assert len({s.admission_no for s in plan.students}) == 48

def test_fixture_references_and_fees_are_complete():
    plan = build_academic_plan(today=date(2026, 12, 27))
    classes = {c.id for c in plan.classes}
    sections = {s.id for s in plan.sections}
    assert all(e.class_id in classes and e.section_id in sections for e in plan.enrollments)
    assert all(a.target_class_id in classes for a in plan.admissions)
    assert all(t.assigned_class_id is None or t.assigned_class_id in classes for t in plan.teachers)
    assert all(t.assigned_section_id is None or t.assigned_section_id in sections for t in plan.teachers)
    assert len(plan.teachers) == 12
    components, requests = fee_fixture(plan)
    assert len(components) == 24 and len(requests) == 48
    assert len({r.request_id for r in requests}) == len(requests)
    assert {c.amount for c in components if c.kind == 'MONTHLY'} == {Decimal('150'), Decimal('200'), Decimal('250')}
    assert any(r.tuition_amount == Decimal('500') for r in requests)
    assert all(a.attendance_date <= date(2026, 12, 27) for a in plan.attendance)


def test_student_profiles_have_valid_synthetic_identifiers_and_cross_class_siblings():
    plan = build_academic_plan(today=date(2026, 12, 28))
    families = Counter()
    for student in plan.students:
        profile = EnrollmentProfile.model_validate(student.profile_data)
        assert profile.aadhaar.startswith('000001')
        assert student.guardian_name == profile.father_name
        assert profile.address and profile.blood_group and profile.previous_school_name and profile.previous_marks
        families[(profile.father_aadhaar, profile.mother_aadhaar)] += 1
    assert len({student.profile_data['aadhaar'] for student in plan.students}) == 48
    assert len(families) == 12 and set(families.values()) == {4}
    active_session = next(session for session in plan.sessions if session.is_active)
    by_id = {student.id: student for student in plan.students}
    current_family_classes = {}
    for enrollment in plan.enrollments:
        if enrollment.academic_session_id == active_session.id:
            family = by_id[enrollment.student_id].profile_data['father_aadhaar']
            current_family_classes.setdefault(family, set()).add(enrollment.class_id)
    assert all(len(classes) == 3 for classes in current_family_classes.values())
    assert all(enrollment.remarks for enrollment in plan.enrollments)


def test_subject_results_match_enrollment_history_and_do_not_include_future_exams():
    plan = build_academic_plan(today=date(2026, 12, 28))
    results, _, _ = student_records_fixture(plan, today=date(2026, 12, 28))
    assert len(results) == 648 and len({result.id for result in results}) == 648
    enrollments = {enrollment.id: enrollment for enrollment in plan.enrollments}
    current_session = next(session for session in plan.sessions if session.is_active)
    for result in results:
        assert result.enrollment_id in enrollments
        assert result.subject_id in {subject.id for subject in plan.subjects}
        assert 0 <= result.marks_obtained <= result.maximum_marks == 100
        if enrollments[result.enrollment_id].academic_session_id == current_session.id:
            assert result.assessment_name == 'Half-yearly examination'
    earlier_results, _, _ = student_records_fixture(plan, today=date(2026, 11, 1))
    assert len(earlier_results) == 432
    assert all(enrollments[result.enrollment_id].academic_session_id != current_session.id for result in earlier_results)


def test_seed_timetables_have_qualified_teachers_and_no_conflicts():
    plan = build_academic_plan(today=date(2026, 12, 28))
    _, plans, slots = student_records_fixture(plan, today=date(2026, 12, 28))
    assert len(plans) == 6 and len(slots) == 108
    assert len({slot.id for slot in slots}) == 108
    assert set(Counter((slot.class_id, slot.section_id) for slot in slots).values()) == {18}
    qualified = {(link['teacher_id'], link['subject_id']) for link in plan.subject_links}
    assert all((slot.teacher_id, slot.subject_id) in qualified for slot in slots)
    values = [{key: getattr(slot, key) for key in ['weekday', 'class_id', 'section_id', 'teacher_id', 'start_minute', 'end_minute']} for slot in slots]
    assert not any(conflicts(first, second) for first, second in combinations(values, 2))
    assert all(item.configuration == dict(weekdays=[0, 1, 2, 3, 4], periods_per_day=6, start_minute=540, period_duration=40, schedule_mode='WEEKLY', lunch_after_period=3, lunch_duration=30) for item in plans)
    _, repeat_plans, repeat_slots = student_records_fixture(plan, today=date(2026, 12, 28))
    assert [item.id for item in plans] == [item.id for item in repeat_plans]
    assert [item.id for item in slots] == [item.id for item in repeat_slots]


def test_updated_seed_has_multiple_schools_teacher_experience_and_class_eligibility():
    plan = build_academic_plan(today=date(2026, 12, 28))
    assert all(len(student.profile_data['previous_schools']) == 2 for student in plan.students)
    for teacher in plan.teachers:
        profile = TeacherProfileFields.model_validate(teacher.profile_data)
        assert profile.joining_date and profile.qualifications and len(profile.experience) == 2
        if teacher.assigned_class_id:
            assert teacher.eligible_class_ids == [str(teacher.assigned_class_id)]
        else:
            assert set(teacher.eligible_class_ids) == {str(item.id) for item in plan.classes}
    _, _, slots = student_records_fixture(plan, today=date(2026, 12, 28))
    teachers = {teacher.id: teacher for teacher in plan.teachers}
    assert all(can_teach_class(teachers[slot.teacher_id], slot.class_id, slot.section_id) for slot in slots)
