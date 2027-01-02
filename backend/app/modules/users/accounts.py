"""Global Admin management of the five fixed Basic staff accounts."""
import uuid
from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.deps import DbSession, SchoolAdmin, SchoolAccess
from app.core.permissions import STAFF_ROLES
from app.core.security import hash_password
from app.modules.auth.models import Role, User, user_roles
from app.modules.root.models import School, SchoolModule
from app.modules.core_setup.models import AcademicSession, SchoolClass, Section, Subject
from app.modules.users.models import Teacher

router = APIRouter(prefix='/users', tags=['School user management'])
school_router = APIRouter(prefix='/school', tags=['School shared context'])


class AccountCreate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    role: str
    password: str = Field(min_length=8, max_length=128)


class AccountUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    role: str
    is_active: bool = True
    password: str | None = Field(default=None, min_length=8, max_length=128)


def account_read(user):
    return dict(id=str(user.id), full_name=user.full_name, email=user.email, role=next((role.code for role in user.roles if role.code in STAFF_ROLES), None), is_active=user.is_active, must_set_password=user.must_set_password)


async def basic_school(db, school_id, lock=False):
    query = select(School).where(School.id == school_id)
    school = await db.scalar(query.with_for_update() if lock else query)
    if not school or school.bundle_code != 'BASIC':
        raise HTTPException(403, 'Basic staff management is unavailable for this school')
    return school


async def check_slot(db, school_id, role, exclude=None):
    if role not in STAFF_ROLES:
        raise HTTPException(403, 'Only the five fixed staff roles may be assigned here')
    query = select(User.id).join(user_roles, user_roles.c.user_id == User.id).where(User.school_id == school_id, user_roles.c.role_code == role)
    if exclude:
        query = query.where(User.id != exclude)
    if await db.scalar(query.limit(1)):
        raise HTTPException(409, detail={'code': 'ROLE_LIMIT_REACHED', 'message': 'This role already has its one permitted user. Edit or reactivate the existing account.'})


@router.get('')
async def list_accounts(db: DbSession, admin: SchoolAdmin):
    await basic_school(db, admin.school_id)
    users = (await db.scalars(select(User).where(User.school_id == admin.school_id).order_by(User.full_name))).all()
    staff = [user for user in users if any(role.code in STAFF_ROLES for role in user.roles) and not any(role.code == 'GLOBAL_ADMIN' for role in user.roles)]
    return dict(users=[account_read(user) for user in staff], slots=[dict(role=role, used=sum(any(item.code == role for item in user.roles) for user in users), limit=1) for role in STAFF_ROLES])


@router.post('', status_code=201)
async def create_account(payload: AccountCreate, db: DbSession, admin: SchoolAdmin):
    await basic_school(db, admin.school_id, lock=True)
    await check_slot(db, admin.school_id, payload.role)
    role = await db.get(Role, payload.role)
    if not role:
        raise HTTPException(409, 'Apply the staff role migration before creating accounts')
    user = User(school_id=admin.school_id, full_name=payload.full_name, email=str(payload.email).lower(), password_hash=hash_password(payload.password), roles=[role], must_set_password=True)
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'This email already has an account in the school') from exc
    return account_read(user)


@router.put('/{user_id}')
async def update_account(user_id: uuid.UUID, payload: AccountUpdate, db: DbSession, admin: SchoolAdmin):
    await basic_school(db, admin.school_id, lock=True)
    user = await db.scalar(select(User).where(User.id == user_id, User.school_id == admin.school_id))
    if not user:
        raise HTTPException(404, 'User not found')
    if any(role.code in {'GLOBAL_ADMIN', 'ROOT'} for role in user.roles):
        raise HTTPException(403, 'Administrator accounts cannot be managed by the staff account API')
    if payload.role not in STAFF_ROLES:
        raise HTTPException(403, 'Only the five fixed staff roles may be assigned here')
    current_role = next((role.code for role in user.roles if role.code in STAFF_ROLES), None)
    if payload.role != current_role:
        raise HTTPException(409, detail={'code': 'ROLE_IMMUTABLE', 'message': 'A user role cannot be changed after creation.'})
    await check_slot(db, admin.school_id, current_role, exclude=user.id)
    if user.is_active != payload.is_active or payload.password:
        user.session_version += 1
    user.full_name, user.email, user.is_active = payload.full_name, str(payload.email).lower(), payload.is_active
    if payload.password:
        user.password_hash = hash_password(payload.password)
        user.must_set_password = True
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, 'This email already has an account in the school') from exc
    return account_read(user)


@school_router.get('/branding')
async def branding(db: DbSession, user: SchoolAccess):
    school = await db.get(School, user.school_id)
    if not school:
        raise HTTPException(404, 'School not found')
    modules = list((await db.scalars(select(SchoolModule.module_code).where(SchoolModule.school_id == user.school_id))).all())
    active = await db.scalar(select(AcademicSession.name).where(AcademicSession.school_id == user.school_id, AcademicSession.is_active.is_(True), AcademicSession.end_date >= date.today()).limit(1))
    return dict(active_session_name=active, id=str(school.id), school_code=school.school_code, name=school.name, bundle_code=school.bundle_code, module_codes=modules, theme_config={key: value for key, value in school.theme_config.items() if key in {'preset', 'logo_url', 'logo_data', 'board_type', 'affiliation_no'}})


@school_router.get('/lookups')
async def lookups(db: DbSession, user: SchoolAccess):
    from app.core.permissions import allowed
    result = {}
    for key, model, scope in [('classes', SchoolClass, 'classes'), ('sections', Section, 'classes'), ('subjects', Subject, 'subjects')]:
        rows = (await db.scalars(select(model).where(model.school_id == user.school_id))).all() if allowed(user.role, scope) else []
        result[key] = [dict(id=str(row.id), name=row.name, **({'class_id': str(row.class_id)} if key == 'sections' else {})) for row in rows]
    teachers = (await db.scalars(select(Teacher).where(Teacher.school_id == user.school_id))).all() if allowed(user.role, 'classes') else []
    # Class-teacher display labels are part of the class roster, not teacher profiles.
    result['class_teachers'] = [dict(id=str(row.id), full_name=row.full_name, assigned_section_id=str(row.assigned_section_id) if row.assigned_section_id else None) for row in teachers if row.assigned_section_id]
    return result
