"""Fixed school permissions. Unknown roles/resources fail closed."""

STAFF_ROLES = (
    "CLASS_TEACHER",
    "OFFICE_CLERK",
    "FEE_COLLECTOR",
    "ACADEMIC_CONTROLLER",
    "VIEWER",
)
SCHOOL_ROLES = ("GLOBAL_ADMIN", *STAFF_ROLES)
RESOURCES = {
    "dashboard",
    "sessions",
    "classes",
    "subjects",
    "students",
    "student_profile",
    "student_academics",
    "teachers",
    "teacher_profile",
    "admissions",
    "attendance",
    "timetable",
    "promotion",
    "fees",
    "fee_structures",
    "fee_collection",
    "documents",
    "settings",
    "users",
    "branding",
    "lookups",
    "events",
    "document_issuance",
}
READ = {
    "CLASS_TEACHER": {
        "student_profile",
        "student_academics",
        "dashboard",
        "sessions",
        "classes",
        "subjects",
        "students",
        "attendance",
        "timetable",
        "branding",
        "lookups",
        "events",
    },
    "OFFICE_CLERK": {
        "dashboard",
        "sessions",
        "classes",
        "subjects",
        "students",
        "student_profile",
        "teachers",
        "teacher_profile",
        "admissions",
        "documents",
        "branding",
        "lookups",
        "events",
    },
    "FEE_COLLECTOR": {
        "students",
        "student_profile",
        "dashboard",
        "sessions",
        "classes",
        "fees",
        "fee_structures",
        "fee_collection",
        "branding",
        "lookups",
        "events",
    },
    "ACADEMIC_CONTROLLER": {
        "dashboard",
        "sessions",
        "classes",
        "subjects",
        "students",
        "student_profile",
        "student_academics",
        "teachers",
        "teacher_profile",
        "attendance",
        "timetable",
        "promotion",
        "documents",
        "branding",
        "lookups",
        "events",
    },
    "VIEWER": RESOURCES - {"settings", "users", "promotion", "document_issuance"},
}
WRITE = {
    "CLASS_TEACHER": {"attendance"},
    "OFFICE_CLERK": {
        "admissions",
        "student_profile",
        "teacher_profile",
        "document_issuance",
    },
    "FEE_COLLECTOR": {"fee_collection"},
    "ACADEMIC_CONTROLLER": {
        "events",
        "sessions",
        "classes",
        "subjects",
        "timetable",
        "promotion",
        "student_academics",
        "document_issuance",
    },
    "VIEWER": set(),
}


def allowed(role, resource, write=False):
    if resource not in RESOURCES:
        return False
    return role == "GLOBAL_ADMIN" or resource in (WRITE if write else READ).get(
        role, set()
    )


def request_resource(path, method):
    """Classify registered school routes; child mutation scopes precede parents."""
    path = path.removeprefix("/api/v1").rstrip("/")
    parts = path.strip("/").split("/")
    if parts[:1] == ["users"] or parts[:2] == ["school", "users"]:
        return "users"
    if parts[:1] != ["school"]:
        return None
    area = parts[1] if len(parts) > 1 else ""
    if area in {"settings", "theme"}:
        return "settings"
    if area == "certificates":
        return "documents" if method in {"GET", "HEAD"} else "document_issuance"
    if area == "setup":
        return {
            "sessions": "sessions",
            "classes": "classes",
            "sections": "classes",
            "subjects": "subjects",
        }.get(parts[2] if len(parts) > 2 else "")
    if area == "fees":
        return (
            "fee_structures"
            if "components" in parts
            else "fee_collection"
            if method not in {"GET", "HEAD"}
            else "fees"
        )
    if area == "students":
        if "attendance" in parts:
            return "attendance"
        if "documents" in parts:
            return "documents" if method in {"GET", "HEAD"} else "document_issuance"
        if "results" in parts or "remarks" in parts:
            return "student_academics"
        if "profile" in parts or (len(parts) == 3 and method in {"GET", "HEAD"}):
            return "student_profile"
        return "students"
    if area == "teachers":
        if "documents" in parts:
            return "documents" if method in {"GET", "HEAD"} else "document_issuance"
        return "teacher_profile" if method in {"POST", "PUT", "PATCH"} else "teachers"
    if area in {"enrollments", "student-tools"}:
        return "promotion"
    return area if area in RESOURCES else None


def can_issue_document(role, recipient_type, certificate_type):
    if role == "GLOBAL_ADMIN":
        return True
    if recipient_type != "STUDENT":
        return False
    return (role == "OFFICE_CLERK" and certificate_type in {"ID_CARD", "BONAFIDE"}) or (
        role == "ACADEMIC_CONTROLLER" and certificate_type == "REPORT_CARD"
    )
