"""Versioned import vocabulary, mapped explicitly to existing CampusOS models."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Layout:
    sheet: str
    headers: tuple[str, ...]
    required: tuple[str, ...]
    example: tuple


LAYOUTS = {
    "classes": Layout(
        "Classes & Sections",
        ("title", "division", "room_label", "seat_limit"),
        ("title",),
        ("5", "A", "Room 101", 40),
    ),
    "subjects": Layout(
        "Subjects",
        ("code", "title", "category", "class_titles"),
        ("code", "title"),
        ("MATH", "Mathematics", "CORE", "5"),
    ),
    "teachers": Layout(
        "Teachers",
        (
            "staff_reference",
            "display_name",
            "mobile",
            "email_address",
            "birth_date",
            "qualifications",
            "job_title",
            "subject_reference",
            "residential_address",
            "emergency_name",
            "emergency_phone",
        ),
        ("staff_reference", "display_name"),
        (
            "LEGACY-T-001",
            "Meera Rao",
            "+919900001111",
            "meera@example.edu",
            "1990-04-12",
            "B.Ed.",
            "Subject teacher",
            "MATH",
            "12 School Road",
            "Ravi Rao",
            "+919900001112",
        ),
    ),
    "students": Layout(
        "Students & Dues",
        (
            "student_reference",
            "display_name",
            "sex",
            "birth_date",
            "class_title",
            "division",
            "register_number",
            "guardian",
            "guardian_mobile",
            "opening_balance",
            "residential_address",
            "emergency_name",
            "emergency_phone",
        ),
        (
            "student_reference",
            "display_name",
            "class_title",
            "register_number",
            "guardian",
            "guardian_mobile",
        ),
        (
            "LEGACY-S-001",
            "Aarav Rao",
            "MALE",
            "2015-07-21",
            "5",
            "A",
            1,
            "Ravi Rao",
            "+919900001112",
            "1250.00",
            "12 School Road",
            "Ravi Rao",
            "+919900001112",
        ),
    ),
}
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_REQUEST_BYTES = 9 * 1024 * 1024
MAX_ROWS = 10000


def key(value):
    return str(value or "").strip().casefold()
