import uuid
from typing import Literal
from datetime import date, datetime, time, timedelta, timezone
from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select, or_, func, delete
from app.core.deps import CurrentUserDep, DbSession
from app.modules.audit.models import AuditLog

router = APIRouter(prefix="/audit-logs", tags=["Audit logs"])


@router.get("")
async def list_audit(
    db: DbSession,
    user: CurrentUserDep,
    q: str = "",
    module: str = "",
    action: str = "",
    role: str = "",
    school_code: str = "",
    start: date | None = None,
    end: date | None = None,
    sort_by: Literal[
        "time", "actor", "role", "school", "module", "action", "summary"
    ] = "time",
    sort_direction: Literal["asc", "desc"] = "desc",
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=100),
):
    if user.role not in {"ROOT", "GLOBAL_ADMIN"} or (
        user.role == "GLOBAL_ADMIN" and not user.school_id
    ):
        raise HTTPException(403, "Audit logs are restricted to administrators")
    filters = [] if user.role == "ROOT" else [AuditLog.school_id == user.school_id]
    for field, value in [
        (AuditLog.module, module),
        (AuditLog.action, action),
        (AuditLog.role, role),
        (AuditLog.school_code, school_code),
    ]:
        if value:
            filters.append(field == value)
    if q:
        filters.append(
            or_(AuditLog.summary.ilike(f"%{q}%"), AuditLog.actor.ilike(f"%{q}%"))
        )
    if start:
        filters.append(
            AuditLog.created_at >= datetime.combine(start, time.min, timezone.utc)
        )
    if end:
        filters.append(
            AuditLog.created_at
            < datetime.combine(end + timedelta(days=1), time.min, timezone.utc)
        )
    count = await db.scalar(select(func.count()).select_from(AuditLog).where(*filters))
    column = {"time": AuditLog.created_at, "school": AuditLog.school_code}.get(
        sort_by, getattr(AuditLog, sort_by, AuditLog.created_at)
    )
    rows = (
        await db.scalars(
            select(AuditLog)
            .where(*filters)
            .order_by(
                column.asc() if sort_direction == "asc" else column.desc(), AuditLog.id
            )
            .offset((page - 1) * limit)
            .limit(limit)
        )
    ).all()
    return dict(
        total=count,
        rows=[
            dict(
                id=str(row.id),
                time=row.created_at,
                actor=row.actor,
                role=row.role,
                module=row.module,
                action=row.action,
                summary=row.summary,
                **({"school": row.school_code} if user.role == "ROOT" else {}),
            )
            for row in rows
        ],
    )


@router.get("/{record_id}")
async def audit_details(record_id: uuid.UUID, db: DbSession, user: CurrentUserDep):
    if user.role not in {"ROOT", "GLOBAL_ADMIN"} or (
        user.role == "GLOBAL_ADMIN" and not user.school_id
    ):
        raise HTTPException(403, "Audit logs are restricted to administrators")
    query = select(AuditLog).where(AuditLog.id == record_id)
    if user.role != "ROOT":
        query = query.where(AuditLog.school_id == user.school_id)
    row = await db.scalar(query)
    if not row:
        raise HTTPException(404, "Audit entry not found")
    return dict(summary=row.summary, changes=row.changes or {})


@router.delete("")
async def delete_logs(
    db: DbSession,
    user: CurrentUserDep,
    confirmation: str,
    q: str = "",
    module: str = "",
    action: str = "",
    role: str = "",
    school_code: str = "",
    start: date | None = None,
    end: date | None = None,
):
    if user.role not in {"ROOT", "GLOBAL_ADMIN"} or (
        user.role == "GLOBAL_ADMIN" and not user.school_id
    ):
        raise HTTPException(403, "Audit logs are restricted to administrators")
    if confirmation != "DELETE LOGS":
        raise HTTPException(422, "Confirm with DELETE LOGS")
    filters = [] if user.role == "ROOT" else [AuditLog.school_id == user.school_id]
    for field, value in [
        (AuditLog.module, module),
        (AuditLog.action, action),
        (AuditLog.role, role),
        (AuditLog.school_code, school_code),
    ]:
        if value:
            filters.append(field == value)
    if q:
        filters.append(
            or_(AuditLog.summary.ilike(f"%{q}%"), AuditLog.actor.ilike(f"%{q}%"))
        )
    if start:
        filters.append(
            AuditLog.created_at >= datetime.combine(start, time.min, timezone.utc)
        )
    if end:
        filters.append(
            AuditLog.created_at
            < datetime.combine(end + timedelta(days=1), time.min, timezone.utc)
        )
    result = await db.execute(delete(AuditLog).where(*filters))
    from app.modules.audit.service import audit
    from app.modules.root.models import School

    school = await db.get(School, user.school_id) if user.school_id else None
    audit(
        db,
        user,
        "Audit Logs",
        "DELETE",
        f"Deleted {result.rowcount} audit log entries",
        school.school_code if school else "Platform",
    )
    await db.commit()
    return {"deleted": result.rowcount}
