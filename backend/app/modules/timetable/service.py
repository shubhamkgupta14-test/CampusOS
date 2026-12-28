"""Bounded constraint search using actual lesson intervals, not period labels."""
from collections import defaultdict
from time import monotonic


def overlaps(first, second):
    return first['weekday'] == second['weekday'] and first['start_minute'] < second['end_minute'] and second['start_minute'] < first['end_minute']


def conflicts(first, second):
    same_class = first['class_id'] == second['class_id'] and (first['section_id'] is None or second['section_id'] is None or first['section_id'] == second['section_id'])
    return overlaps(first, second) and (first['teacher_id'] == second['teacher_id'] or same_class)


def generate_schedule(payload, existing):
    start = payload.start_time.hour * 60 + payload.start_time.minute
    loads = payload.requirements
    occupied = defaultdict(list)
    for slot in existing:
        occupied[slot['weekday']].append(slot)
    candidates = []
    for load in loads:
        options = []
        for day in sorted(payload.weekdays):
            for period in range(payload.periods_per_day):
                slot = dict(class_id=load.class_id, section_id=load.section_id, teacher_id=load.teacher_id, subject_id=load.subject_id,
                    weekday=day, period_number=period + 1, start_minute=start + period * payload.period_duration, end_minute=start + (period + 1) * payload.period_duration)
                if not any(conflicts(slot, old) for old in occupied[day]):
                    options.append(slot)
        candidates.append(options)
    remaining = [load.periods_per_week for load in loads]
    assigned = []
    subject_days = defaultdict(int)
    class_days = defaultdict(int)
    deadline = monotonic() + 4
    nodes = 0

    def search():
        nonlocal nodes
        nodes += 1
        if nodes > 12000 or monotonic() > deadline:
            raise ValueError('Scheduling search reached its limit. Reduce the teaching load or generate fewer classes together.')
        if not any(remaining):
            return True
        choice = None
        available = []
        for index, count in enumerate(remaining):
            if not count:
                continue
            options = [slot for slot in candidates[index] if not any(conflicts(slot, other) for other in occupied[slot['weekday']])]
            if len(options) < count:
                return False
            if choice is None or len(options) / count < len(available) / remaining[choice]:
                choice, available = index, options
        load = loads[choice]
        available.sort(key=lambda slot: (subject_days[(choice, slot['weekday'])], class_days[(load.class_id, load.section_id, slot['weekday'])], slot['period_number'], slot['weekday']))
        for slot in available:
            day = slot['weekday']
            occupied[day].append(slot)
            assigned.append(slot)
            remaining[choice] -= 1
            subject_days[(choice, day)] += 1
            class_days[(load.class_id, load.section_id, day)] += 1
            if search():
                return True
            class_days[(load.class_id, load.section_id, day)] -= 1
            subject_days[(choice, day)] -= 1
            remaining[choice] += 1
            assigned.pop()
            occupied[day].pop()
        return False

    if not search():
        raise ValueError('No conflict-free timetable fits this teaching load. Add periods, change teachers, or reduce weekly subject periods.')
    return assigned
