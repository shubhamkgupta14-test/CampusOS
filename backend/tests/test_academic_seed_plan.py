from collections import Counter
from datetime import date
from decimal import Decimal
from app.seed_academic_demo import build_academic_plan, fee_fixture
from app.core.human_id import valid_human_id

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
