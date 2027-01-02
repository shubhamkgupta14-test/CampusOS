def can_teach_class(teacher, class_id, section_id=None):
    scopes = getattr(teacher, "eligible_class_sections", None)
    if scopes is not None:
        return any(
            str(scope["class_id"]) == str(class_id)
            and str(scope.get("section_id") or "") == str(section_id or "")
            for scope in scopes
        )
    return teacher.eligible_class_ids is None or str(class_id) in {
        str(value) for value in teacher.eligible_class_ids
    }
