import uuid
from decimal import Decimal
from sqlalchemy import select
from fastapi import HTTPException

from app.modules.root.models import School, SchoolModule, SchoolStatus
from app.modules.core_setup.models import SchoolClass, Section, Subject, ClassSubject
from app.modules.users.models import Teacher, teacher_subjects
from app.modules.admissions.models import Student, Gender, StudentStatus
from app.modules.enrollments.models import StudentEnrollment
from app.modules.audit.service import audit
from .models import MigrationBatch
from .layout import key
from .validation import context, validate_rows


async def import_rows(
    db, user, session_id, request_id, validation_key, skip_invalid, data
):
    school = await db.scalar(
        select(School)
        .where(School.id == user.school_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not school or school.status != SchoolStatus.ACTIVE:
        raise HTTPException(403, "School access is disabled")
    previous = await db.scalar(
        select(MigrationBatch).where(
            MigrationBatch.school_id == user.school_id,
            MigrationBatch.request_id == request_id,
        )
    )
    if previous:
        if (
            previous.content_fingerprint != validation_key
            or previous.skip_invalid != skip_invalid
            or previous.academic_session_id != session_id
        ):
            raise HTTPException(
                409, "This import request was already used with different data"
            )
        return {**previous.result_data, "replayed": True}
    session, tables = await context(db, user.school_id, session_id)
    selected, report = validate_rows(data, tables)
    if not report["valid_count"] or (report["error_count"] and not skip_invalid):
        raise HTTPException(
            422,
            {
                "message": "Resolve validation errors or explicitly skip invalid rows",
                **report,
            },
        )
    required_modules = {"CORE_SETUP"}
    if selected["students"]:
        required_modules.add("SIS")
    if any(row.opening_balance > 0 for row in selected["students"]):
        required_modules.add("FEES_BASIC")
    enabled = set(
        (
            await db.scalars(
                select(SchoolModule.module_code).where(
                    SchoolModule.school_id == user.school_id
                )
            )
        ).all()
    )
    if not required_modules.issubset(enabled):
        raise HTTPException(
            403,
            "Enable the required academic, student and fee modules before importing these records",
        )
    counts = dict(
        classes=0, sections=0, subjects=0, teachers=0, students=0, enrollments=0
    )
    old_flag = db.info.get("bulk_migration")
    db.info["bulk_migration"] = True
    try:
        classes = {key(row.name): row for row in tables["classes"]}
        sections = {(row.class_id, key(row.name)): row for row in tables["sections"]}
        subjects = {key(row.code): row for row in tables["subjects"]}
        new_sections = []
        for row in selected["classes"]:
            item = classes.get(key(row.title))
            if item is None:
                item = SchoolClass(
                    id=uuid.uuid4(),
                    school_id=user.school_id,
                    name=row.title,
                    display_order=len(classes),
                    room_label=row.room_label if not row.division else "",
                    seat_limit=row.seat_limit if not row.division else None,
                )
                db.add(item)
                classes[key(row.title)] = item
                counts["classes"] += 1
            if row.division and (item.id, key(row.division)) not in sections:
                section = Section(
                    id=uuid.uuid4(),
                    school_id=user.school_id,
                    class_id=item.id,
                    name=row.division,
                    room_label=row.room_label,
                    seat_limit=row.seat_limit,
                )
                new_sections.append(section)
                sections[(item.id, key(row.division))] = section
                counts["sections"] += 1
        await db.flush()
        db.add_all(new_sections)
        await db.flush()
        for row in selected["subjects"]:
            item = Subject(
                id=uuid.uuid4(),
                school_id=user.school_id,
                name=row.title,
                code=row.code,
                category=row.category,
            )
            db.add(item)
            subjects[key(row.code)] = item
        await db.flush()
        for row in selected["subjects"]:
            for target in {
                key(value) for value in row.class_titles.split(",") if value.strip()
            }:
                db.add(
                    ClassSubject(
                        school_id=user.school_id,
                        academic_session_id=session.id,
                        class_id=classes[target].id,
                        subject_id=subjects[key(row.code)].id,
                    )
                )
        counts["subjects"] = len(selected["subjects"])
        teacher_links = []
        for row in selected["teachers"]:
            item = Teacher(
                id=uuid.uuid4(),
                school_id=user.school_id,
                employee_code=row.staff_reference,
                full_name=row.display_name,
                email=str(row.email_address) if row.email_address else None,
                phone=row.mobile or None,
                eligible_class_ids=[],
                eligible_class_sections=[],
                profile_data={
                    "dob": row.birth_date.isoformat() if row.birth_date else None,
                    "qualifications": row.qualifications,
                    "designation": row.job_title,
                    "address": row.residential_address,
                    "emergency_contact_name": row.emergency_name,
                    "emergency_contact_phone": row.emergency_phone,
                },
            )
            db.add(item)
            if row.subject_reference:
                teacher_links.append(
                    dict(
                        teacher_id=item.id,
                        subject_id=subjects[key(row.subject_reference)].id,
                    )
                )
        await db.flush()
        if teacher_links:
            await db.execute(teacher_subjects.insert(), teacher_links)
        counts["teachers"] = len(selected["teachers"])
        opening_total = Decimal("0")
        enrollments = []
        for row in selected["students"]:
            student = Student(
                id=uuid.uuid4(),
                school_id=user.school_id,
                admission_no=row.student_reference,
                full_name=row.display_name,
                gender=Gender(row.sex) if row.sex else None,
                dob=row.birth_date,
                guardian_name=row.guardian,
                guardian_phone=row.guardian_mobile,
                profile_data={
                    "address": row.residential_address,
                    "emergency_contact_name": row.emergency_name,
                    "emergency_contact_phone": row.emergency_phone,
                },
            )
            db.add(student)
            class_id = classes[key(row.class_title)].id
            enrollments.append(
                StudentEnrollment(
                    school_id=user.school_id,
                    student_id=student.id,
                    academic_session_id=session.id,
                    class_id=class_id,
                    section_id=sections[(class_id, key(row.division))].id
                    if row.division
                    else None,
                    roll_no=row.register_number,
                    status=StudentStatus.ACTIVE,
                    opening_balance=row.opening_balance,
                )
            )
            opening_total += row.opening_balance
        await db.flush()
        db.add_all(enrollments)
        await db.flush()
        counts["students"] = counts["enrollments"] = len(selected["students"])
        result = dict(
            imported=counts,
            skipped=report["invalid_count"],
            opening_total=f"{opening_total:.2f}",
            session_name=session.name,
            replayed=False,
        )
        db.add(
            MigrationBatch(
                school_id=user.school_id,
                academic_session_id=session.id,
                request_id=request_id,
                content_fingerprint=validation_key,
                skip_invalid=skip_invalid,
                result_data=result,
            )
        )
        audit(
            db,
            user,
            "Data Migration",
            "BULK_MIGRATION_COMPLETED",
            f"Imported {counts['classes']} classes, {counts['sections']} sections, {counts['subjects']} subjects, {counts['teachers']} teachers and {counts['students']} students into {session.name}; opening dues INR {opening_total:.2f}; skipped {report['invalid_count']} rows",
            school.school_code,
        )
        await db.commit()
        return result
    finally:
        if old_flag is None:
            db.info.pop("bulk_migration", None)
        else:
            db.info["bulk_migration"] = old_flag
