from fastapi import APIRouter, HTTPException, status
from datetime import date
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.modules.core_setup.models import AcademicSession

from app.core.deps import DbSession, SchoolAdmin
from app.modules.root.models import School
from app.modules.root.schemas import SchoolRead
from app.modules.root.service import THEMES
from app.modules.school_settings.schemas import SchoolProfileUpdate, ThemeUpdate

router = APIRouter(prefix="/school", tags=["School settings"])


async def own_school(db: DbSession, school_id) -> School:
    school = await db.get(School, school_id)
    if not school:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "School not found")
    school.active_session_name = await db.scalar(
        select(AcademicSession.name)
        .where(
            AcademicSession.school_id == school_id,
            AcademicSession.is_active.is_(True),
            AcademicSession.end_date >= date.today(),
        )
        .limit(1)
    )
    return school


@router.get("/settings", response_model=SchoolRead)
async def get_settings(db: DbSession, user: SchoolAdmin) -> School:
    return await own_school(db, user.school_id)


@router.patch("/settings", response_model=SchoolRead)
async def update_settings(
    payload: SchoolProfileUpdate, db: DbSession, user: SchoolAdmin
) -> School:
    school = await own_school(db, user.school_id)
    if payload.school_code is not None:
        await db.scalar(
            select(School).where(School.id == user.school_id).with_for_update()
        )
        if await db.scalar(
            select(School.id).where(
                School.school_code == payload.school_code, School.id != user.school_id
            )
        ):
            raise HTTPException(409, "School code is already in use")
        school.school_code = payload.school_code
    school.name = payload.name
    school.theme_config = {
        **school.theme_config,
        **{
            key: (getattr(payload, key) or "")
            for key in (
                "address",
                "affiliation_no",
                "board_type",
                "email",
                "phone",
                "website",
                "logo_data",
                "login_cover_data",
            )
            if key in payload.model_fields_set
        },
    }
    if payload.theme_preset is not None:
        school.theme_config = {**school.theme_config, **THEMES[payload.theme_preset]}
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, "School code is already in use") from exc
    await db.refresh(school)
    return school


@router.patch("/theme", response_model=SchoolRead)
async def update_theme(
    payload: ThemeUpdate, db: DbSession, user: SchoolAdmin
) -> School:
    school = await own_school(db, user.school_id)
    school.theme_config = {**school.theme_config, **THEMES[payload.theme_preset]}
    await db.commit()
    await db.refresh(school)
    return school
