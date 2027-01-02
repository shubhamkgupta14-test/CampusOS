"""Validate a two-way teacher exchange without mutating either timetable."""
from fastapi import HTTPException
from app.modules.timetable.service import conflicts, overlaps
from app.modules.users.eligibility import can_teach_class

SLOT_FIELDS = ('class_id', 'section_id', 'subject_id', 'teacher_id', 'weekday', 'period_number', 'start_minute', 'end_minute')


def slot_values(row):
    return {key: getattr(row, key) for key in SLOT_FIELDS}


def swap_proposal(payload, target_teacher_id, sources, others, teachers, qualifications, plans):
    if not sources or len({row.teacher_id for row in sources}) != 1:
        raise HTTPException(409, 'A swap needs an assigned teacher in the selected period')
    source_teacher_id = sources[0].teacher_id
    if source_teacher_id == target_teacher_id:
        raise HTTPException(409, 'Choose a different teacher to swap')
    days = {row.weekday for row in sources}
    targets = [row for row in others if row.teacher_id == target_teacher_id and any(overlaps(slot_values(row), slot_values(source)) for source in sources)]
    if len(targets) != len(sources) or {row.weekday for row in targets} != days:
        raise HTTPException(409, 'This teacher must have exactly one matching lesson on every affected day')
    if len({(row.class_id, row.section_id, row.period_number) for row in targets}) != 1:
        raise HTTPException(409, 'Repeating swaps must exchange the same two timetable cells on every day')
    for target in targets:
        source = next(row for row in sources if row.weekday == target.weekday)
        if (source.start_minute, source.end_minute) != (target.start_minute, target.end_minute):
            raise HTTPException(409, 'Swap is available only for lessons with the same start and end times')
    source_plan = plans.get((sources[0].class_id, sources[0].section_id))
    target_plan = plans.get((targets[0].class_id, targets[0].section_id))
    if not source_plan or not target_plan:
        raise HTTPException(409, 'Both lessons need a saved timetable plan')
    source_days = set(source_plan.configuration['weekdays']) if source_plan.configuration.get('schedule_mode') == 'DAILY' else {payload.weekday}
    if days != source_days:
        raise HTTPException(409, 'The source repeating timetable is incomplete and cannot be swapped')
    expected_days = set(target_plan.configuration['weekdays']) if target_plan.configuration.get('schedule_mode') == 'DAILY' else {payload.weekday}
    if days != expected_days:
        raise HTTPException(409, 'The two timetable patterns affect different days and cannot be swapped')
    target_teacher, source_teacher = teachers.get(target_teacher_id), teachers.get(source_teacher_id)
    if not target_teacher or not source_teacher:
        raise HTTPException(404, 'Teacher not found')
    if (target_teacher_id, payload.subject_id) not in qualifications or not can_teach_class(target_teacher, payload.class_id, payload.section_id):
        raise HTTPException(409, 'The requested teacher is not eligible for this subject and class')
    if any((source_teacher_id, target.subject_id) not in qualifications or not can_teach_class(source_teacher, target.class_id, target.section_id) for target in targets):
        raise HTTPException(409, 'The currently assigned teacher is not eligible for the other lesson’s subject or class')
    changes = [(row, target_teacher_id, payload.subject_id) for row in sources] + [(row, source_teacher_id, row.subject_id) for row in targets]
    proposals = [{**slot_values(row), 'teacher_id': teacher_id, 'subject_id': subject_id} for row, teacher_id, subject_id in changes]
    remaining = [row for row in others if row not in targets]
    if any(conflicts(proposal, slot_values(row)) for proposal in proposals for row in remaining):
        raise HTTPException(409, 'This swap conflicts with another teacher or class assignment')
    if any(conflicts(first, second) for index, first in enumerate(proposals) for second in proposals[index + 1:]):
        raise HTTPException(409, 'The exchanged lessons would overlap')
    return changes
