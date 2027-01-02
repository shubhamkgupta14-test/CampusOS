import uuid
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from app.core.deps import DbSession, SchoolAccess
from app.modules.root.models import School, SchoolModule, SchoolStatus
from app.modules.admissions.models import Student
from app.modules.core_setup.models import AcademicSession, SchoolClass
from app.modules.enrollments.models import StudentEnrollment
from app.modules.fees.models import FeeComponent, FeePayment, FeePaymentAllocation
from app.modules.fees.schemas import ComponentInput, CollectionInput
from pydantic import BaseModel, Field
from decimal import Decimal
from typing import Literal
from app.modules.fees.calculations import money, session_months
from app.modules.fees.service import ledgers, receipt, collect, allocation_preview

async def require_fees(db: DbSession, user: SchoolAccess):
    enabled = await db.scalar(select(SchoolModule.school_id).join(School, School.id == SchoolModule.school_id).where(SchoolModule.school_id == user.school_id, SchoolModule.module_code == 'FEES_BASIC', School.status == SchoolStatus.ACTIVE))
    if not enabled:
        raise HTTPException(403, 'Basic Fees is not enabled for this school')

router = APIRouter(prefix='/school/fees', tags=['Basic fees'], dependencies=[Depends(require_fees)])

async def fee_scope(db, school_id, session_id, class_id):
    session = await db.scalar(select(AcademicSession).where(AcademicSession.id == session_id, AcademicSession.school_id == school_id))
    school_class = await db.scalar(select(SchoolClass).where(SchoolClass.id == class_id, SchoolClass.school_id == school_id))
    if not session or not school_class:
        raise HTTPException(404, 'Session or class not found')
    try:
        session_months(session.start_date, session.end_date)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

async def locked_structure(db, school_id, session_id, class_id):
    return bool(await db.scalar(select(FeePayment.id).join(StudentEnrollment, StudentEnrollment.id == FeePayment.enrollment_id).join(FeePaymentAllocation, FeePaymentAllocation.payment_id == FeePayment.id).where(FeePaymentAllocation.school_id == school_id, FeePaymentAllocation.component_id.is_not(None), FeePayment.school_id == school_id, StudentEnrollment.school_id == school_id, StudentEnrollment.academic_session_id == session_id, StudentEnrollment.class_id == class_id).limit(1)))

def component_read(item, locked=False):
    return dict(id=str(item.id), academic_session_id=str(item.academic_session_id), class_id=str(item.class_id), name=item.name, kind=item.kind, amount=money(item.amount), locked=locked)

@router.get('/components')
async def components(db: DbSession, user: SchoolAccess, academic_session_id: uuid.UUID | None = None):
    query = select(FeeComponent).where(FeeComponent.school_id == user.school_id)
    if academic_session_id:
        query = query.where(FeeComponent.academic_session_id == academic_session_id)
    items = (await db.scalars(query.order_by(FeeComponent.name))).all()
    locked = {}
    result = []
    for item in items:
        key = (item.academic_session_id, item.class_id)
        if key not in locked:
            locked[key] = await locked_structure(db, user.school_id, *key)
        result.append(component_read(item, locked[key]))
    return result

async def save_component(payload, db, user, item_id=None, commit=True):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    await fee_scope(db, user.school_id, payload.academic_session_id, payload.class_id)
    item = None
    if item_id:
        item = await db.scalar(select(FeeComponent).where(FeeComponent.id == item_id, FeeComponent.school_id == user.school_id))
        if not item:
            raise HTTPException(404, 'Fee component not found')
        if await locked_structure(db, user.school_id, item.academic_session_id, item.class_id):
            raise HTTPException(409, 'This class/session fee structure is locked because payments exist')
    if await locked_structure(db, user.school_id, payload.academic_session_id, payload.class_id):
        raise HTTPException(409, 'This class/session fee structure is locked because payments exist')
    values = payload.model_dump()
    values['name'] = values['name'].strip()
    if not values['name']:
        raise HTTPException(400, 'Fee component name is required')
    duplicate = await db.scalar(select(FeeComponent.id).where(FeeComponent.school_id == user.school_id, FeeComponent.academic_session_id == payload.academic_session_id, FeeComponent.class_id == payload.class_id, func.lower(FeeComponent.name) == values['name'].lower(), FeeComponent.id != item_id if item_id else True))
    if duplicate:
        raise HTTPException(409, 'A fee component with this name already exists')
    if item:
        for key, value in values.items():
            setattr(item, key, value)
    else:
        item = FeeComponent(school_id=user.school_id, **values)
        db.add(item)
    if commit:
        await db.commit()
    else:
        await db.flush()
    return component_read(item)

@router.post('/components', status_code=201)
async def create_component(payload: ComponentInput, db: DbSession, user: SchoolAccess):
    try:
        return await save_component(payload, db, user)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'Only one monthly tuition component is allowed per class/session; names must be unique') from exc

@router.put('/components/{item_id}')
async def update_component(item_id: uuid.UUID, payload: ComponentInput, db: DbSession, user: SchoolAccess):
    try:
        return await save_component(payload, db, user, item_id)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'Only one monthly tuition component is allowed per class/session; names must be unique') from exc

@router.delete('/components/{item_id}', status_code=204)
async def delete_component(item_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    await db.scalar(select(School).where(School.id == user.school_id).with_for_update())
    item = await db.scalar(select(FeeComponent).where(FeeComponent.id == item_id, FeeComponent.school_id == user.school_id))
    if not item:
        raise HTTPException(404, 'Fee component not found')
    if await locked_structure(db, user.school_id, item.academic_session_id, item.class_id):
        raise HTTPException(409, 'Fee structures with payments cannot be deleted')
    await db.delete(item)
    await db.commit()
    return Response(status_code=204)

@router.get('/register')
async def register(db: DbSession, user: SchoolAccess, academic_session_id: uuid.UUID):
    if not await db.scalar(select(AcademicSession.id).where(AcademicSession.id == academic_session_id, AcademicSession.school_id == user.school_id)):
        raise HTTPException(404, 'Session not found')
    return [row for row in await ledgers(db, user.school_id) if row['academic_session_id'] == str(academic_session_id)]

async def student_ledger(db, user, student):
    history = await ledgers(db, user.school_id, [student.id])
    payments = (await db.scalars(select(FeePayment).where(FeePayment.school_id == user.school_id, FeePayment.student_id == student.id).order_by(FeePayment.paid_at.desc()))).all()
    return {'student_id': str(student.id), 'admission_no': student.admission_no, 'name': student.full_name, 'history': history, 'payments': [{'id': str(p.id), 'receipt_no': p.receipt_no, 'paid_at': p.paid_at.isoformat(), 'amount': money(p.amount), 'session_name': p.snapshot['session_name']} for p in payments]}

@router.get('/lookup')
async def lookup(db: DbSession, user: SchoolAccess, admission_no: str):
    student = await db.scalar(select(Student).where(Student.school_id == user.school_id, func.lower(Student.admission_no) == admission_no.strip().lower()))
    if not student:
        raise HTTPException(404, 'No enrolled student matches this ID')
    return await student_ledger(db, user, student)

@router.get('/students/{student_id}')
async def history(student_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    student = await db.scalar(select(Student).where(Student.school_id == user.school_id, Student.id == student_id))
    if not student:
        raise HTTPException(404, 'Student not found')
    return await student_ledger(db, user, student)

@router.post('/preview')
async def preview(payload: CollectionInput, db: DbSession, user: SchoolAccess):
    enrollment = await db.scalar(select(StudentEnrollment).where(StudentEnrollment.id == payload.enrollment_id, StudentEnrollment.school_id == user.school_id))
    if not enrollment:
        raise HTTPException(404, 'Enrollment not found')
    ledger = next(row for row in await ledgers(db, user.school_id, [enrollment.student_id]) if row['enrollment_id'] == str(enrollment.id))
    try:
        return allocation_preview(payload, ledger)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

@router.post('/payments', status_code=201)
async def payment(payload: CollectionInput, db: DbSession, user: SchoolAccess):
    try:
        return await collect(db, user, payload)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'Payment was not saved. Refresh the ledger and try again.') from exc
    except Exception:
        await db.rollback()
        raise

@router.get('/receipts/{payment_id}')
async def get_receipt(payment_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    return await receipt(db, user.school_id, payment_id)


class BatchComponentRow(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    kind: Literal['MONTHLY', 'OTHER']
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)

class BatchComponents(BaseModel):
    academic_session_id: uuid.UUID
    class_id: uuid.UUID
    components: list[BatchComponentRow] = Field(min_length=1, max_length=50)

@router.post('/components/batch', status_code=201)
async def create_components(payload: BatchComponents, db: DbSession, user: SchoolAccess):
    try:
        result = []
        for row in payload.components:
            component = ComponentInput(academic_session_id=payload.academic_session_id, class_id=payload.class_id, **row.model_dump())
            result.append(await save_component(component, db, user, commit=False))
        await db.commit()
        return result
    except (IntegrityError, HTTPException) as exc:
        await db.rollback()
        if isinstance(exc, HTTPException):
            raise
        raise HTTPException(409, 'Only one monthly tuition component is allowed; component names must be unique') from exc
