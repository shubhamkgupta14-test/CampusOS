from fastapi import APIRouter

from app.core.deps import CurrentUserDep, DbSession
from app.modules.auth.schemas import CurrentUser, RootLoginRequest, SchoolLoginRequest, TokenResponse
from app.modules.auth.service import authenticate_root, authenticate_school

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/root/login", response_model=TokenResponse)
async def root_login(payload: RootLoginRequest, db: DbSession) -> TokenResponse:
    return await authenticate_root(db, payload.email, payload.password)


@router.post("/login", response_model=TokenResponse)
async def school_login(payload: SchoolLoginRequest, db: DbSession) -> TokenResponse:
    return await authenticate_school(db, payload.school_code, payload.email, payload.password)


@router.get("/me", response_model=CurrentUser)
async def me(user: CurrentUserDep) -> CurrentUser:
    return CurrentUser(
        id=user.id, school_id=user.school_id, email=user.email, full_name=user.full_name, role=user.role
    )
