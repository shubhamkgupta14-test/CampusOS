import uuid
from datetime import date
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from app.core.deps import DbSession, SchoolAccess
from app.modules.events.models import SchoolEvent

router = APIRouter(prefix='/school/events', tags=['Events and holidays'])


class EventInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    title: str = Field(min_length=2, max_length=160)
    description: str = Field(default='', max_length=2000)
    start_date: date
    end_date: date
    is_holiday: bool = False
    location: str = Field(default='', max_length=200)

    @model_validator(mode='after')
    def valid_dates(self):
        if self.end_date < self.start_date:
            raise ValueError('End date must be on or after the start date')
        return self


@router.get('')
async def list_events(db: DbSession, user: SchoolAccess):
    return (await db.scalars(select(SchoolEvent).where(SchoolEvent.school_id == user.school_id).order_by(SchoolEvent.start_date.desc()))).all()


@router.post('', status_code=201)
async def create_event(payload: EventInput, db: DbSession, user: SchoolAccess):
    event = SchoolEvent(school_id=user.school_id, **payload.model_dump())
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event


async def owned(event_id, db, user):
    event = await db.scalar(select(SchoolEvent).where(SchoolEvent.id == event_id, SchoolEvent.school_id == user.school_id))
    if not event:
        raise HTTPException(404, 'Event not found')
    return event


@router.put('/{event_id}')
async def edit_event(event_id: uuid.UUID, payload: EventInput, db: DbSession, user: SchoolAccess):
    event = await owned(event_id, db, user)
    for key, value in payload.model_dump().items():
        setattr(event, key, value)
    await db.commit()
    await db.refresh(event)
    return event


@router.delete('/{event_id}', status_code=204)
async def delete_event(event_id: uuid.UUID, db: DbSession, user: SchoolAccess):
    await db.delete(await owned(event_id, db, user))
    await db.commit()
    return Response(status_code=204)
