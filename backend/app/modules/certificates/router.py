import uuid
import base64
from io import BytesIO
import qrcode
from datetime import date, datetime, UTC
from decimal import Decimal
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select, func, or_
from app.core.deps import DbSession, SchoolAccess
from app.core.permissions import can_issue_document, can_read_document
from app.modules.documents.router import require_documents
from app.modules.certificates.models import Certificate
from app.modules.root.models import School
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject
from app.modules.admissions.models import Student, StudentResult
from app.modules.enrollments.models import StudentEnrollment
from app.modules.users.models import Teacher

router = APIRouter(
    prefix="/school/certificates",
    tags=["Certificates"],
    dependencies=[Depends(require_documents)],
)


class IssueCertificate(BaseModel):
    request_id: uuid.UUID
    recipient_type: Literal["STUDENT", "TEACHER"]
    student_id: uuid.UUID | None = None
    teacher_id: uuid.UUID | None = None
    academic_session_id: uuid.UUID | None = None
    certificate_type: Literal[
        "BONAFIDE",
        "NO_DUES",
        "TC",
        "ID_CARD",
        "REPORT_CARD",
        "EMPLOYMENT_CERTIFICATE",
        "EXPERIENCE_LETTER",
        "RELIEVING_LETTER",
    ] = "BONAFIDE"
    purpose: str = Field(default="", max_length=500)
    assessment_name: str | None = Field(default=None, max_length=80)
    clearance_confirmed: bool = False
    issue_date: date | None = None
    orientation: Literal["LANDSCAPE", "PORTRAIT"] = "LANDSCAPE"
    include_qr: bool = False
    last_working_date: date | None = None

    @model_validator(mode="after")
    def valid_recipient(self):
        if (
            self.recipient_type == "STUDENT"
            and (not self.student_id or self.teacher_id)
        ) or (
            self.recipient_type == "TEACHER"
            and (not self.teacher_id or self.student_id)
        ):
            raise ValueError("Choose exactly one matching recipient")
        if self.recipient_type == "TEACHER" and self.certificate_type in {
            "TC",
            "REPORT_CARD",
        }:
            raise ValueError(
                "Transfer certificates and report cards are student documents"
            )
        if self.recipient_type == "STUDENT" and self.certificate_type in {
            "EMPLOYMENT_CERTIFICATE",
            "EXPERIENCE_LETTER",
            "RELIEVING_LETTER",
        }:
            raise ValueError("Employment certificates are teacher documents")
        if self.certificate_type == "REPORT_CARD" and not self.assessment_name:
            raise ValueError("Choose an assessment")
        if self.certificate_type == "RELIEVING_LETTER" and not self.last_working_date:
            raise ValueError("Choose the last working date")
        if (
            self.certificate_type == "NO_DUES"
            and self.recipient_type == "TEACHER"
            and not self.clearance_confirmed
        ):
            raise ValueError("Confirm that school dues and assets are cleared")
        if (
            self.certificate_type == "NO_DUES"
            and self.issue_date
            and self.issue_date != date.today()
        ):
            raise ValueError("No Dues must use the current clearance date")
        return self


def brief(row):
    s = row.snapshot_data
    return dict(
        id=str(row.id),
        recipient_type=row.recipient_type,
        student_id=str(row.student_id) if row.student_id else None,
        teacher_id=str(row.teacher_id) if row.teacher_id else None,
        academic_session_id=str(row.academic_session_id)
        if row.academic_session_id
        else None,
        certificate_type=row.certificate_type,
        certificate_no=row.certificate_no,
        purpose=row.purpose,
        issued_at=row.issued_at,
        recipient_name=s.get("recipient_name")
        or s.get("student_name")
        or s.get("teacher_name"),
        recipient_code=s.get("recipient_code")
        or s.get("admission_no")
        or s.get("employee_code"),
        session_name=s.get("session_name", "-"),
        issue_date=s.get("issued_on") or row.issued_at.date().isoformat(),
        issued_by=s.get("issued_by", "Not recorded"),
        details=certificate_details(row),
    )


def certificate_details(row):
    s = row.snapshot_data
    if row.certificate_type == "FEE_RECEIPT":
        return "Payment proof / " + str(s.get("fee_receipt", {}).get("amount", ""))
    if row.certificate_type == "REPORT_CARD":
        return s.get("assessment_name") or "Assessment not recorded"
    if row.certificate_type == "ID_CARD":
        return (
            f"Class {s.get('class_name','-')} / {s.get('section_name') or '-'} / Roll {s.get('roll_no','-')}"
            if row.recipient_type == "STUDENT"
            else s.get("designation") or "Staff"
        )
    return row.purpose or s.get("purpose") or "General verification"


def detail(row):
    return {**brief(row), "snapshot_data": row.snapshot_data}


@router.get("")
async def list_certificates(
    db: DbSession,
    user: SchoolAccess,
    student_id: uuid.UUID | None = None,
    teacher_id: uuid.UUID | None = None,
    academic_session_id: uuid.UUID | None = None,
    recipient_type: Literal["STUDENT", "TEACHER"] | None = None,
    certificate_type: str = "",
    q: str = Query("", max_length=160),
):
    query = select(Certificate).where(Certificate.school_id == user.school_id)
    if user.role == "CLASS_TEACHER":
        query = query.where(Certificate.certificate_type == "REPORT_CARD")
    elif user.role == "FEE_COLLECTOR":
        query = query.where(Certificate.certificate_type.in_(["FEE_RECEIPT", "NO_DUES"]), Certificate.recipient_type == "STUDENT")
    for field, value in [
        (Certificate.student_id, student_id),
        (Certificate.teacher_id, teacher_id),
        (Certificate.academic_session_id, academic_session_id),
        (Certificate.recipient_type, recipient_type),
        (Certificate.certificate_type, certificate_type),
    ]:
        if value:
            query = query.where(field == value)
    if q:
        query = query.where(
            or_(
                Certificate.certificate_no.ilike(f"%{q}%"),
                Certificate.snapshot_data["recipient_name"].as_string().ilike(f"%{q}%"),
                Certificate.purpose.ilike(f"%{q}%"),
                Certificate.snapshot_data["assessment_name"]
                .as_string()
                .ilike(f"%{q}%"),
                Certificate.snapshot_data["class_name"].as_string().ilike(f"%{q}%"),
                Certificate.snapshot_data["recipient_code"].as_string().ilike(f"%{q}%"),
            )
        )
    return [
        brief(row)
        for row in (
            await db.scalars(
                query.order_by(Certificate.issued_at.desc(), Certificate.id)
            )
        ).all()
    ]


@router.get("/{certificate_id}")
async def get_certificate(certificate_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    row = await db.scalar(
        select(Certificate).where(
            Certificate.id == certificate_id, Certificate.school_id == user.school_id
        )
    )
    if not row:
        raise HTTPException(404, "Certificate not found")
    if not can_read_document(user.role, row.certificate_type) or (user.role == "FEE_COLLECTOR" and row.recipient_type != "STUDENT"):
        raise HTTPException(403, "Your role cannot access this document type")
    return detail(row)


def check_issue_permission(payload, user):
    if not can_issue_document(
        user.role, payload.recipient_type, payload.certificate_type
    ):
        raise HTTPException(403, "Your role cannot generate this document type")


async def authorized_issue(payload: IssueCertificate, user: SchoolAccess):
    check_issue_permission(payload, user)
    return payload


@router.post("", status_code=201)
async def issue_certificate(
    payload: Annotated[IssueCertificate, Depends(authorized_issue)],
    db: DbSession,
    user: SchoolAccess,
):
    return await create_certificate(payload, db, user)


async def create_certificate(payload, db, user, *, commit=True, bulk_request=None):
    check_issue_permission(payload, user)
    school = await db.scalar(
        select(School).where(School.id == user.school_id).with_for_update()
    )
    request = payload.model_dump(mode="json")
    if bulk_request:
        request.update(bulk_request)
    previous = await db.scalar(
        select(Certificate).where(
            Certificate.school_id == user.school_id,
            Certificate.request_id == payload.request_id,
        )
    )
    if previous:
        if {
            **previous.request_data,
            "clearance_confirmed": previous.request_data.get(
                "clearance_confirmed", False
            ),
            "issue_date": previous.request_data.get("issue_date"),
            "orientation": previous.request_data.get("orientation", "LANDSCAPE"),
            "include_qr": previous.request_data.get("include_qr", False),
            "last_working_date": previous.request_data.get("last_working_date"),
        } != request:
            raise HTTPException(
                409, "This issue request was already used for other details"
            )
        return detail(previous)
    session_id = payload.academic_session_id
    if session_id:
        session = await db.scalar(
            select(AcademicSession).where(
                AcademicSession.school_id == user.school_id,
                AcademicSession.id == session_id,
            )
        )
        if not session:
            raise HTTPException(404, "Academic session not found")
    else:
        session = await db.scalar(
            select(AcademicSession)
            .where(
                AcademicSession.school_id == user.school_id,
                AcademicSession.is_active.is_(True),
                AcademicSession.end_date >= date.today(),
            )
            .limit(1)
        )
        session_id = session.id if session else None
    theme = school.theme_config or {}
    snapshot = dict(
        template_version=2,
        orientation=payload.orientation,
        last_working_date=payload.last_working_date.isoformat()
        if payload.last_working_date
        else None,
        school_logo=theme.get("logo_data", ""),
        school_email=theme.get("email", ""),
        school_phone=theme.get("phone", ""),
        theme_accent=theme.get("accent", "#0EA5E9"),
        school_name=school.name,
        school_code=school.school_code,
        school_address=theme.get("address", ""),
        affiliation_no=theme.get("affiliation_no", ""),
        theme_color=theme.get("primary", "#2563EB"),
        session_name=session.name if session else "-",
        issued_on=(payload.issue_date or date.today()).isoformat(),
        issued_by=user.full_name,
        purpose=payload.purpose,
        recipient_type=payload.recipient_type,
        certificate_type=payload.certificate_type,
    )
    if payload.recipient_type == "STUDENT":
        row = (
            await db.execute(
                select(Student, StudentEnrollment, SchoolClass, Section)
                .join(StudentEnrollment, StudentEnrollment.student_id == Student.id)
                .join(SchoolClass, SchoolClass.id == StudentEnrollment.class_id)
                .outerjoin(Section, Section.id == StudentEnrollment.section_id)
                .where(
                    Student.school_id == user.school_id,
                    Student.id == payload.student_id,
                    StudentEnrollment.school_id == user.school_id,
                    SchoolClass.school_id == user.school_id,
                    or_(Section.id.is_(None), Section.school_id == user.school_id),
                    StudentEnrollment.academic_session_id == session_id,
                )
            )
        ).first()
        if not row:
            raise HTTPException(
                404, "Student enrollment not found in the selected session"
            )
        student, enrollment, school_class, section = row
        profile = student.profile_data or {}
        snapshot.update(
            recipient_name=student.full_name,
            recipient_code=student.admission_no,
            student_name=student.full_name,
            admission_no=student.admission_no,
            guardian_name=profile.get("father_name") or student.guardian_name,
            guardian_phone=student.guardian_phone,
            gender=student.gender.value if student.gender else None,
            dob=student.dob.isoformat() if student.dob else None,
            class_name=school_class.name,
            section_name=section.name if section else None,
            roll_no=enrollment.roll_no,
            remarks=enrollment.remarks,
        )
        if payload.certificate_type == "REPORT_CARD":
            results = (
                await db.execute(
                    select(StudentResult, Subject.name)
                    .join(Subject, Subject.id == StudentResult.subject_id)
                    .where(
                        StudentResult.school_id == user.school_id,
                        Subject.school_id == user.school_id,
                        StudentResult.enrollment_id == enrollment.id,
                        StudentResult.assessment_name == payload.assessment_name,
                    )
                    .order_by(Subject.name)
                )
            ).all()
            if not results:
                raise HTTPException(
                    409, "Record assessment results before issuing a report card"
                )
            obtained = sum((r.marks_obtained for r, _ in results), Decimal(0))
            maximum = sum((r.maximum_marks for r, _ in results), Decimal(0))
            snapshot.update(
                assessment_name=payload.assessment_name,
                results=[
                    dict(
                        subject_name=name,
                        marks_obtained=str(r.marks_obtained),
                        maximum_marks=str(r.maximum_marks),
                        grade=result_grade(r.marks_obtained, r.maximum_marks),
                    )
                    for r, name in results
                ],
                total_obtained=str(obtained),
                total_maximum=str(maximum),
                percentage=str(round(obtained / maximum * 100, 2)),
            )
    else:
        teacher = await db.scalar(
            select(Teacher).where(
                Teacher.school_id == user.school_id, Teacher.id == payload.teacher_id
            )
        )
        if not teacher:
            raise HTTPException(404, "Teacher not found")
        profile = teacher.profile_data or {}
        if (
            payload.last_working_date
            and profile.get("joining_date")
            and payload.last_working_date < date.fromisoformat(profile["joining_date"])
        ):
            raise HTTPException(
                422, "Last working date cannot be before the joining date"
            )
        snapshot.update(
            recipient_name=teacher.full_name,
            recipient_code=teacher.employee_code,
            teacher_name=teacher.full_name,
            employee_code=teacher.employee_code,
            designation=profile.get("designation") or "Teacher",
            joining_date=profile.get("joining_date"),
            employment_type=profile.get("employment_type") or "Regular",
            email=teacher.email,
            phone=teacher.phone,
        )
    if payload.certificate_type == "NO_DUES":
        if payload.recipient_type == "STUDENT":
            from app.modules.root.models import SchoolModule
            from app.modules.fees.service import ledgers

            if not await db.scalar(
                select(SchoolModule.school_id).where(
                    SchoolModule.school_id == user.school_id,
                    SchoolModule.module_code == "FEES_BASIC",
                )
            ):
                raise HTTPException(
                    409, "Enable fees and verify fee structures before issuing No Dues"
                )
            history = await ledgers(db, user.school_id, [payload.student_id])
            if any(Decimal(row.get("enrollment_due", row["session_due"])) > 0 for row in history):
                from app.modules.certificates.pending_fees import pending_fee_details

                raise HTTPException(409, pending_fee_details(history, session_id))
            if not history or any(not row["configured"] for row in history):
                raise HTTPException(
                    409,
                    "Configure fee structures for every recorded session before issuing No Dues",
                )
            snapshot["clearance_sessions"] = [row["session_name"] for row in history]
        else:
            snapshot["clearance_confirmed"] = True
        snapshot["clearance_as_of"] = snapshot["issued_on"]
    if payload.include_qr and payload.certificate_type == "ID_CARD":
        image = qrcode.make(snapshot["recipient_code"])
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        snapshot["qr_data"] = "data:image/png;base64," + base64.b64encode(
            buffer.getvalue()
        ).decode("ascii")
    sequence = (
        await db.scalar(
            select(func.max(Certificate.sequence_no)).where(
                Certificate.school_id == user.school_id
            )
        )
        or 0
    ) + 1
    year_label = (session.name if session else str(date.today().year)).replace("/", "-")
    number = f'{school.school_code}/CERT/{"STF/" if payload.recipient_type=="TEACHER" else ""}{year_label}/{sequence:04d}'
    snapshot["certificate_no"] = number
    item = Certificate(
        school_id=user.school_id,
        academic_session_id=session_id,
        recipient_type=payload.recipient_type,
        student_id=payload.student_id,
        teacher_id=payload.teacher_id,
        certificate_type=payload.certificate_type,
        certificate_no=number,
        purpose=payload.purpose,
        snapshot_data=snapshot,
        issued_by=user.id,
        issued_at=datetime.now(UTC),
        sequence_no=sequence,
        request_id=payload.request_id,
        request_data=request,
    )
    db.add(item)
    from app.modules.audit.service import audit

    audit(
        db,
        user,
        "Certificates",
        "CREATE",
        f'Issued {payload.certificate_type.replace("_"," ").title()} {number} for {snapshot["recipient_name"]}',
        school.school_code,
    )
    if commit:
        await db.commit()
    else:
        await db.flush()
    await db.refresh(item)
    return detail(item)


def result_grade(obtained, maximum):
    percentage = Decimal(str(obtained)) / Decimal(str(maximum)) * 100
    for threshold, grade in [
        (90, "A+"),
        (80, "A"),
        (70, "B+"),
        (60, "B"),
        (50, "C+"),
        (40, "C"),
        (33, "D"),
    ]:
        if percentage >= threshold:
            return grade
    return "F"


class BulkIdCards(BaseModel):
    request_id: uuid.UUID
    recipient_type: Literal['STUDENT', 'TEACHER'] = 'STUDENT'
    academic_session_id: uuid.UUID | None = None
    class_id: uuid.UUID | None = None
    section_id: uuid.UUID | None = None
    class_ids: list[uuid.UUID] = Field(default_factory=list, max_length=100)
    section_ids: list[uuid.UUID] = Field(default_factory=list, max_length=500)
    orientation: Literal['LANDSCAPE', 'PORTRAIT'] = 'LANDSCAPE'
    include_qr: bool = False


@router.post('/bulk-id-cards', status_code=201)
async def bulk_id_cards(payload: BulkIdCards, db: DbSession, user: SchoolAccess):
    if not can_issue_document(user.role, payload.recipient_type, 'ID_CARD'):
        raise HTTPException(403, 'Your role cannot generate ID cards')
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    options = payload.model_dump(mode='json')
    batch = {'bulk_request_id': str(payload.request_id), 'bulk_options': options}
    previous = (await db.scalars(select(Certificate).where(Certificate.school_id == user.school_id, Certificate.request_data['bulk_request_id'].as_string() == str(payload.request_id)).order_by(Certificate.sequence_no))).all()
    if previous:
        if BulkIdCards.model_validate(previous[0].request_data['bulk_options']).model_dump(mode='json') != options:
            raise HTTPException(409, 'This bulk request was already used for other details')
        return [detail(row) for row in previous]
    class_ids = set(payload.class_ids or ([payload.class_id] if payload.class_id else []))
    section_ids = set(payload.section_ids or ([payload.section_id] if payload.section_id else []))
    if class_ids:
        valid = set((await db.scalars(select(SchoolClass.id).where(SchoolClass.school_id == user.school_id, SchoolClass.id.in_(class_ids)))).all())
        if valid != class_ids:
            raise HTTPException(404, 'One or more classes were not found')
    if section_ids:
        valid = set((await db.scalars(select(Section.id).where(Section.school_id == user.school_id, Section.id.in_(section_ids), Section.class_id.in_(class_ids)))).all())
        if valid != section_ids:
            raise HTTPException(400, 'Sections must belong to the selected classes')
    if payload.recipient_type == 'STUDENT':
        if not payload.academic_session_id or not class_ids:
            raise HTTPException(422, 'Choose an academic session and at least one class')
        query = select(Student.id).join(StudentEnrollment, StudentEnrollment.student_id == Student.id).where(Student.school_id == user.school_id, StudentEnrollment.school_id == user.school_id, StudentEnrollment.academic_session_id == payload.academic_session_id, StudentEnrollment.class_id.in_(class_ids), StudentEnrollment.status == 'ACTIVE')
        if section_ids:
            query = query.where(StudentEnrollment.section_id.in_(section_ids))
        recipients = list(dict.fromkeys((await db.scalars(query.order_by(Student.full_name, Student.id))).all()))
    else:
        teachers = (await db.scalars(select(Teacher).where(Teacher.school_id == user.school_id).order_by(Teacher.full_name, Teacher.id))).all()
        from app.modules.users.eligibility import can_teach_class
        sections = (await db.scalars(select(Section).where(Section.school_id == user.school_id, Section.class_id.in_(class_ids)))).all() if class_ids else []
        scopes = [(class_id, section.id) for class_id in class_ids for section in sections if section.class_id == class_id and (not section_ids or section.id in section_ids)]
        scopes += [(class_id, None) for class_id in class_ids if not any(section.class_id == class_id for section in sections)]
        recipients = [teacher.id for teacher in teachers if not class_ids or any(can_teach_class(teacher, class_id, section_id) for class_id, section_id in scopes)]
    if not recipients:
        raise HTTPException(404, 'No recipients match the selected filters')
    if len(recipients) > 1000:
        raise HTTPException(422, 'Select fewer classes to print at most 1000 cards per batch')
    documents = []
    for recipient_id in recipients:
        documents.append(await create_certificate(IssueCertificate(request_id=uuid.uuid5(payload.request_id, str(recipient_id)), recipient_type=payload.recipient_type, student_id=recipient_id if payload.recipient_type == 'STUDENT' else None, teacher_id=recipient_id if payload.recipient_type == 'TEACHER' else None, academic_session_id=payload.academic_session_id, certificate_type='ID_CARD', orientation=payload.orientation, include_qr=payload.include_qr), db, user, commit=False, bulk_request=batch))
    await db.commit()
    return documents
