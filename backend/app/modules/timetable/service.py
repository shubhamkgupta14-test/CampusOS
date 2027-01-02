"""Bounded school-wide scheduling using clock intervals and teacher availability."""

from collections import defaultdict
from time import monotonic


def overlaps(first, second):
    return (
        first["weekday"] == second["weekday"]
        and first["start_minute"] < second["end_minute"]
        and second["start_minute"] < first["end_minute"]
    )


def conflicts(first, second):
    same_class = first["class_id"] == second["class_id"] and (
        first["section_id"] is None
        or second["section_id"] is None
        or first["section_id"] == second["section_id"]
    )
    return overlaps(first, second) and (
        first["teacher_id"] == second["teacher_id"] or same_class
    )


def period_windows(configuration):
    start = configuration["start_minute"]
    duration = configuration["period_duration"]
    lunch_after = configuration.get("lunch_after_period")
    lunch_duration = configuration.get("lunch_duration", 0)
    return [
        dict(
            period_number=index + 1,
            start_minute=start
            + index * duration
            + (lunch_duration if lunch_after and index >= lunch_after else 0),
            end_minute=start
            + (index + 1) * duration
            + (lunch_duration if lunch_after and index >= lunch_after else 0),
        )
        for index in range(configuration["periods_per_day"])
    ]


def schedule_configuration(payload):
    return dict(
        weekdays=sorted(payload.weekdays),
        periods_per_day=payload.periods_per_day,
        start_minute=payload.start_time.hour * 60 + payload.start_time.minute,
        period_duration=payload.period_duration,
        schedule_mode=payload.schedule_mode,
        lunch_after_period=payload.lunch_after_period,
        lunch_duration=payload.lunch_duration,
    )


def generate_schedule(payload, existing, teacher_options=None, class_teachers=None):
    loads = payload.requirements
    days = sorted(payload.weekdays)
    repeating = payload.schedule_mode == "DAILY"
    windows = period_windows(schedule_configuration(payload))
    occupied = defaultdict(list)
    for slot in existing:
        occupied[slot["weekday"]].append(slot)
    candidates = []
    for load in loads:
        teachers = (
            [load.teacher_id]
            if load.teacher_id
            else (teacher_options or {}).get(
                (load.subject_id, load.class_id, load.section_id),
                (teacher_options or {}).get((load.subject_id, load.class_id), (teacher_options or {}).get(load.subject_id, [])),
            )
        )
        if not teachers:
            raise ValueError(
                "No qualified teacher is available for one or more subjects. Assign teachers to subjects first."
            )
        options = []
        for day in days[:1] if repeating else days:
            for window in windows:
                for teacher in teachers:
                    if (
                        class_teachers is not None
                        and window["period_number"] == 1
                        and teacher
                        != class_teachers.get((load.class_id, load.section_id))
                    ):
                        continue
                    bundle = [
                        dict(
                            class_id=load.class_id,
                            section_id=load.section_id,
                            teacher_id=teacher,
                            subject_id=load.subject_id,
                            weekday=target,
                            **window,
                        )
                        for target in days
                        if repeating or target == day
                    ]
                    if not any(
                        conflicts(slot, old)
                        for slot in bundle
                        for old in occupied[slot["weekday"]]
                    ):
                        options.append(bundle)
        candidates.append(options)
    remaining = [
        load.periods_per_week // len(days) if repeating else load.periods_per_week
        for load in loads
    ]
    assigned = []
    subject_days, class_days, teacher_load = (
        defaultdict(int),
        defaultdict(int),
        defaultdict(int),
    )
    deadline = monotonic() + 8
    nodes = 0

    def search():
        nonlocal nodes
        nodes += 1
        if nodes > 16000 or monotonic() > deadline:
            raise ValueError(
                "Scheduling search reached its limit. Add teacher capacity, increase periods or reduce the weekly teaching load."
            )
        if not any(remaining):
            return all(
                any(
                    (slot["class_id"], slot["section_id"]) == scope
                    and slot["weekday"] == day
                    and slot["period_number"] == 1
                    for slot in assigned
                )
                for scope in (class_teachers or {})
                for day in days
            )
        # Fill each class teacher's mandatory first period before optional lessons.
        missing = next(
            (
                (scope, day)
                for scope in (class_teachers or {})
                for day in days
                if not any(
                    (slot["class_id"], slot["section_id"]) == scope
                    and slot["weekday"] == day
                    and slot["period_number"] == 1
                    for slot in assigned
                )
            ),
            None,
        )
        if missing:
            scope, day = missing
            first_choices = [
                (index, bundle)
                for index, count in enumerate(remaining)
                if count
                for bundle in candidates[index]
                if (bundle[0]["class_id"], bundle[0]["section_id"]) == scope
                and bundle[0]["period_number"] == 1
                and any(slot["weekday"] == day for slot in bundle)
                and not any(
                    conflicts(slot, other)
                    for slot in bundle
                    for other in occupied[slot["weekday"]]
                )
            ]
            for index, bundle in first_choices:
                remaining[index] -= 1
                for slot in bundle:
                    occupied[slot["weekday"]].append(slot)
                    assigned.append(slot)
                if search():
                    return True
                for slot in reversed(bundle):
                    occupied[slot["weekday"]].pop()
                    assigned.pop()
                remaining[index] += 1
            return False
        choice, available = None, []
        for index, count in enumerate(remaining):
            if not count:
                continue
            if monotonic() > deadline:
                raise ValueError(
                    "Scheduling search reached its limit. Add teacher capacity, increase periods or reduce the weekly teaching load."
                )
            options = [
                bundle
                for bundle in candidates[index]
                if not any(
                    conflicts(slot, other)
                    for slot in bundle
                    for other in occupied[slot["weekday"]]
                )
            ]
            # Different teachers for the same coordinate cannot supply extra periods.
            coordinates = {
                (bundle[0]["weekday"], bundle[0]["period_number"]) for bundle in options
            }
            if len(coordinates) < count:
                return False
            if (
                choice is None
                or len(options) / count < len(available) / remaining[choice]
            ):
                choice, available = index, options
        load = loads[choice]
        available.sort(
            key=lambda bundle: (
                subject_days[(choice, bundle[0]["weekday"])],
                class_days[(load.class_id, load.section_id, bundle[0]["weekday"])],
                teacher_load[bundle[0]["teacher_id"]],
                bundle[0]["period_number"],
                bundle[0]["weekday"],
            )
        )
        for bundle in available:
            remaining[choice] -= 1
            for slot in bundle:
                day = slot["weekday"]
                occupied[day].append(slot)
                assigned.append(slot)
                subject_days[(choice, day)] += 1
                class_days[(load.class_id, load.section_id, day)] += 1
                teacher_load[slot["teacher_id"]] += 1
            if search():
                return True
            for slot in reversed(bundle):
                day = slot["weekday"]
                occupied[day].pop()
                assigned.pop()
                subject_days[(choice, day)] -= 1
                class_days[(load.class_id, load.section_id, day)] -= 1
                teacher_load[slot["teacher_id"]] -= 1
            remaining[choice] += 1
        return False

    if not search():
        raise ValueError(
            "No conflict-free timetable fits the school teaching load. Add periods, change teacher availability or reduce subject periods."
        )
    return assigned
