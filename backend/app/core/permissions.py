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
    "document_uploads",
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
    "teaching_assignments",
}
READ = {
    "CLASS_TEACHER": {
        "timetable",
        "branding",
        "attendance",
        "sessions",
        "subjects",
        "fees",
        "teacher_profile",
        "fee_structures",
        "events",
        "student_academics",
        "documents",
        "lookups",
        "classes",
        "students",
        "teachers",
        "student_profile",
        "dashboard",
    },
    "OFFICE_CLERK": {
        "branding",
        "sessions",
        "subjects",
        "fee_structures",
        "fees",
        "teacher_profile",
        "events",
        "documents",
        "lookups",
        "classes",
        "students",
        "admissions",
        "teachers",
        "student_profile",
        "dashboard",
    },
    "FEE_COLLECTOR": {
        "fee_collection",
        "branding",
        "sessions",
        "fees",
        "fee_structures",
        "events",
        "documents",
        "lookups",
        "classes",
        "students",
        "student_profile",
        "dashboard",
    },
    "ACADEMIC_CONTROLLER": {
        "timetable",
        "branding",
        "attendance",
        "sessions",
        "subjects",
        "promotion",
        "teacher_profile",
        "fees",
        "fee_structures",
        "events",
        "student_academics",
        "documents",
        "lookups",
        "classes",
        "students",
        "teachers",
        "student_profile",
        "dashboard",
    },
    "VIEWER": {
        "fees",
        "timetable",
        "students",
        "branding",
        "subjects",
        "events",
        "dashboard",
        "fee_collection",
        "teacher_profile",
        "student_academics",
        "teachers",
        "documents",
        "fee_structures",
        "lookups",
        "student_profile",
        "attendance",
        "classes",
        "sessions",
        "admissions",
    },
}
WRITE = {
    "CLASS_TEACHER": {"attendance", "student_academics", "document_issuance"},
    "OFFICE_CLERK": {
        "teacher_profile",
        "student_profile",
        "admissions",
        "document_issuance",
    },
    "FEE_COLLECTOR": {"fee_collection", "document_issuance"},
    "ACADEMIC_CONTROLLER": {
        "sessions",
        "subjects",
        "promotion",
        "events",
        "student_academics",
        "document_issuance",
        "teaching_assignments",
        "classes",
        "timetable",
        "fee_structures",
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
    if area == "uploaded-documents":
        return "document_uploads"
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
        if "assignments" in parts:
            return "teaching_assignments"
        if "documents" in parts:
            return "documents" if method in {"GET", "HEAD"} else "document_issuance"
        return "teacher_profile" if method in {"POST", "PUT", "PATCH"} else "teachers"
    if area in {"enrollments", "student-tools"}:
        return "promotion"
    return area if area in RESOURCES else None


DOCUMENT_TYPES = {
    "BONAFIDE",
    "NO_DUES",
    "TC",
    "ID_CARD",
    "REPORT_CARD",
    "EXPERIENCE_LETTER",
    "RELIEVING_LETTER",
    "EMPLOYMENT_CERTIFICATE",
}


def can_issue_document(role, recipient_type, certificate_type):
    if certificate_type not in DOCUMENT_TYPES:
        return False
    if role in {"GLOBAL_ADMIN", "ACADEMIC_CONTROLLER", "OFFICE_CLERK"}:
        return recipient_type in {"STUDENT", "TEACHER"}
    return recipient_type == "STUDENT" and (
        (role == "CLASS_TEACHER" and certificate_type == "REPORT_CARD")
        or (role == "FEE_COLLECTOR" and certificate_type == "NO_DUES")
    )


def can_read_document(role, certificate_type):
    if role in {"GLOBAL_ADMIN", "ACADEMIC_CONTROLLER", "OFFICE_CLERK", "VIEWER"}:
        return True
    return (
        certificate_type == "REPORT_CARD"
        if role == "CLASS_TEACHER"
        else certificate_type in {"FEE_RECEIPT", "NO_DUES"}
        if role == "FEE_COLLECTOR"
        else False
    )

# Uploaded identity files are more restricted than generated certificate history.
for _role in ('OFFICE_CLERK', 'ACADEMIC_CONTROLLER'):
    READ[_role].add('document_uploads')
    WRITE[_role].add('document_uploads')
