def can_teach_class(teacher, class_id):
    # Null is the compatibility value for records inserted by old integrations.
    # The migration and current teacher forms store explicit class-ID lists.
    return teacher.eligible_class_ids is None or str(class_id) in {str(value) for value in teacher.eligible_class_ids}
