from collections import Counter
from datetime import date
from sqlalchemy import select
from pydantic import ValidationError
from fastapi import HTTPException

from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject
from app.modules.users.models import Teacher
from app.modules.admissions.models import Student
from app.modules.enrollments.models import StudentEnrollment
from .layout import LAYOUTS, key
from .schemas import ROW_MODELS


async def context(db, school_id, session_id):
    session = await db.scalar(
        select(AcademicSession).where(
            AcademicSession.school_id == school_id, AcademicSession.id == session_id
        )
    )
    if not session:
        raise HTTPException(404, "Target academic session not found")
    if session.end_date < date.today() or (
        not session.is_active and session.start_date < date.today()
    ):
        raise HTTPException(
            409, "Choose the current active session or an upcoming session"
        )
    tables = {}
    for name, model in [
        ("classes", SchoolClass),
        ("sections", Section),
        ("subjects", Subject),
        ("teachers", Teacher),
        ("students", Student),
    ]:
        tables[name] = list(
            (await db.scalars(select(model).where(model.school_id == school_id))).all()
        )
    tables["enrollments"] = list(
        (
            await db.scalars(
                select(StudentEnrollment).where(
                    StudentEnrollment.school_id == school_id,
                    StudentEnrollment.academic_session_id == session_id,
                )
            )
        ).all()
    )
    for name, attribute in [("classes", "name"), ("subjects", "code")]:
        values = [key(getattr(row, attribute)) for row in tables[name]]
        if len(values) != len(set(values)):
            raise HTTPException(
                409,
                f"Resolve duplicate case-insensitive {name} names/codes before migration",
            )
    return session, tables


def validate_rows(data, tables):
    errors, parsed, invalid = [], {name: {} for name in LAYOUTS}, set()

    def fail(entity, number, field, message):
        errors.append(
            dict(sheet=LAYOUTS[entity].sheet, row=number, field=field, message=message)
        )
        invalid.add((entity, number))

    for entity, rows in data.items():
        for number, raw in rows:
            try:
                parsed[entity][number] = ROW_MODELS[entity].model_validate(raw)
            except ValidationError as exc:
                for error in exc.errors(include_url=False, include_input=False):
                    fail(
                        entity,
                        number,
                        str(error["loc"][0]),
                        error["msg"].removeprefix("Value error, "),
                    )

    def valid(entity):
        return {
            number: row
            for number, row in parsed[entity].items()
            if (entity, number) not in invalid
        }

    def duplicates(entity, field, identity, existing=()):
        counts = Counter(identity(row) for row in parsed[entity].values())
        existing = set(existing)
        for number, row in parsed[entity].items():
            value = identity(row)
            if value in existing or counts[value] > 1:
                fail(
                    entity,
                    number,
                    field,
                    "This identifier/placement is duplicated in the upload or already exists",
                )

    duplicates("classes", "division", lambda row: (key(row.title), key(row.division)))
    duplicates(
        "subjects",
        "code",
        lambda row: key(row.code),
        [key(row.code) for row in tables["subjects"]],
    )
    duplicates(
        "teachers",
        "staff_reference",
        lambda row: key(row.staff_reference),
        [key(row.employee_code) for row in tables["teachers"]],
    )
    duplicates(
        "students",
        "student_reference",
        lambda row: key(row.student_reference),
        [key(row.admission_no) for row in tables["students"]],
    )
    emails = Counter(
        key(row.email_address)
        for row in parsed["teachers"].values()
        if row.email_address
    )
    existing_emails = {key(row.email) for row in tables["teachers"] if row.email}
    for number, row in parsed["teachers"].items():
        if row.email_address and (
            emails[key(row.email_address)] > 1
            or key(row.email_address) in existing_emails
        ):
            fail(
                "teachers",
                number,
                "email_address",
                "A teacher with this email already exists or is duplicated",
            )

    classes = {key(row.name): row for row in tables["classes"]}
    class_names = {row.id: key(row.name) for row in tables["classes"]}
    sections = {
        (class_names[row.class_id], key(row.name)): row
        for row in tables["sections"]
        if row.class_id in class_names
    }
    for number, row in valid("classes").items():
        old = (
            sections.get((key(row.title), key(row.division)))
            if row.division
            else classes.get(key(row.title))
        )
        if old and (
            (row.room_label and row.room_label != old.room_label)
            or (row.seat_limit is not None and row.seat_limit != old.seat_limit)
        ):
            fail(
                "classes",
                number,
                "room_label",
                "Existing class/section metadata differs; omit this setup row to reuse the existing record",
            )
    known_classes = set(classes) | {key(row.title) for row in valid("classes").values()}
    known_sections = set(sections) | {
        (key(row.title), key(row.division))
        for row in valid("classes").values()
        if row.division
    }
    for number, row in valid("subjects").items():
        targets = {key(value) for value in row.class_titles.split(",") if value.strip()}
        if not targets.issubset(known_classes):
            fail(
                "subjects",
                number,
                "class_titles",
                "One or more classes are missing or have invalid import rows",
            )
    known_subjects = {key(row.code) for row in tables["subjects"]} | {
        key(row.code) for row in valid("subjects").values()
    }
    for number, row in valid("teachers").items():
        if row.subject_reference and key(row.subject_reference) not in known_subjects:
            fail(
                "teachers",
                number,
                "subject_reference",
                "Subject is missing or its import row is invalid",
            )
    existing_rolls = {
        (
            class_names[row.class_id],
            key(
                next(
                    (
                        section.name
                        for section in tables["sections"]
                        if section.id == row.section_id
                    ),
                    "",
                )
            ),
            row.roll_no,
        )
        for row in tables["enrollments"]
        if row.class_id in class_names
    }
    duplicates(
        "students",
        "register_number",
        lambda row: (key(row.class_title), key(row.division), row.register_number),
        existing_rolls,
    )
    for number, row in valid("students").items():
        if key(row.class_title) not in known_classes:
            fail(
                "students",
                number,
                "class_title",
                "Class is missing or its import row is invalid",
            )
        elif (
            row.division
            and (key(row.class_title), key(row.division)) not in known_sections
        ):
            fail(
                "students",
                number,
                "division",
                "Section does not belong to this class or has an invalid import row",
            )
    selected = {entity: list(valid(entity).values()) for entity in LAYOUTS}
    totals = {entity: len(rows) for entity, rows in data.items()}
    valid_counts = {entity: len(rows) for entity, rows in selected.items()}
    return selected, dict(
        summary=totals,
        valid_by_entity=valid_counts,
        valid_count=sum(valid_counts.values()),
        invalid_count=sum(totals.values()) - sum(valid_counts.values()),
        error_count=len(errors),
        errors=errors,
    )
