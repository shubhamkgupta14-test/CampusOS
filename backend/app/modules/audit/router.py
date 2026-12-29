from datetime import date, datetime, time, timedelta, timezone
from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select, or_, func
from app.core.deps import CurrentUserDep, DbSession
from app.modules.audit.models import AuditLog

router = APIRouter(prefix='/audit-logs', tags=['Audit logs'])


@router.get('')
async def list_audit(db: DbSession, user: CurrentUserDep, q: str = '', module: str = '', action: str = '', role: str = '', school_code: str = '', start: date | None = None, end: date | None = None, page: int = Query(1, ge=1), limit: int = Query(25, ge=1, le=100)):
    if user.role not in {'ROOT', 'GLOBAL_ADMIN'} or (user.role=='GLOBAL_ADMIN' and not user.school_id):
        raise HTTPException(403, 'Audit logs are restricted to administrators')
    filters = [] if user.role == 'ROOT' else [AuditLog.school_id == user.school_id]
    for field,value in [(AuditLog.module,module),(AuditLog.action,action),(AuditLog.role,role),(AuditLog.school_code,school_code)]:
        if value:
            filters.append(field == value)
    if q:
        filters.append(or_(AuditLog.summary.ilike(f'%{q}%'), AuditLog.actor.ilike(f'%{q}%')))
    if start:
        filters.append(AuditLog.created_at >= datetime.combine(start, time.min, timezone.utc))
    if end:
        filters.append(AuditLog.created_at < datetime.combine(end + timedelta(days=1), time.min, timezone.utc))
    count = await db.scalar(select(func.count()).select_from(AuditLog).where(*filters))
    rows = (await db.scalars(select(AuditLog).where(*filters).order_by(AuditLog.created_at.desc(), AuditLog.id).offset((page-1)*limit).limit(limit))).all()
    return dict(total=count, rows=[dict(time=row.created_at, actor=row.actor, role=row.role, module=row.module, action=row.action, summary=row.summary, **({'school':row.school_code} if user.role == 'ROOT' else {})) for row in rows])
