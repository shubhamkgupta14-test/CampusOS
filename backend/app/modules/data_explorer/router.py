import uuid
from datetime import date
from decimal import Decimal, InvalidOperation
from pydantic import ValidationError
from fastapi import APIRouter, HTTPException, Query, Depends
from typing import Annotated, Literal
from sqlalchemy import select, or_, cast, String, func
from sqlalchemy.exc import IntegrityError
from app.core.deps import DbSession, SchoolAdmin
from app.modules.data_explorer.registry import EDITABLE_SCHEMA_REGISTRY
from app.modules.root.models import School

async def require_explorer_admin(user: SchoolAdmin):
    if not user.school_id:
        raise HTTPException(403,'A school administrator account is required')
    return user


ExplorerAdmin=Annotated[object,Depends(require_explorer_admin)]


router=APIRouter(prefix='/data-explorer',tags=['Global Admin data explorer'])


def config(table):
    if table not in EDITABLE_SCHEMA_REGISTRY:
        raise HTTPException(404,'Table is not available')
    return EDITABLE_SCHEMA_REGISTRY[table]


def predicates(spec,school_id,q):
    model=spec['model']
    conditions=[model.school_id==school_id]
    if q:
        terms=[]
        for column in spec['searchable_columns']:
            if column in spec['foreign']:
                foreign=spec['foreign'][column]
                label=foreign.full_name if hasattr(foreign,'full_name') else foreign.name
                terms.append(getattr(model,column).in_(select(foreign.id).where(foreign.school_id==school_id,label.ilike(f'%{q}%'))))
            else:
                terms.append(cast(getattr(model,column),String).ilike(f'%{q}%'))
        conditions.append(or_(*terms))
    return conditions


async def readable(db,spec,row,school_id):
    result={'id':str(row.id)}
    for key in spec['visible_columns']:
        value=getattr(row,key,None)
        if key in spec['foreign']:
            model=spec['foreign'][key]
            target=await db.scalar(select(model).where(model.id==value,model.school_id==school_id)) if value else None
            value=next((getattr(target,k) for k in ['full_name','name','admission_no'] if target and hasattr(target,k)), '-')
        result[key]=getattr(value,'value',value)
    return result


@router.get('/schema')
async def schema(user: ExplorerAdmin):
    return [dict(key=key,display_name=spec['display_name'],searchable_columns=spec['searchable_columns'],visible_columns=[dict(key=c,label=c.removesuffix('_id').replace('_',' ').title()) for c in spec['visible_columns']],editable_columns=spec['editable_columns']) for key,spec in EDITABLE_SCHEMA_REGISTRY.items()]


@router.get('/search')
async def search(db: DbSession,user: ExplorerAdmin,q: str = Query('',max_length=160)):
    results=[]
    for key,spec in EDITABLE_SCHEMA_REGISTRY.items():
        model=spec['model']
        where=predicates(spec,user.school_id,q)
        total=await db.scalar(select(func.count()).select_from(model).where(*where))
        rows=(await db.scalars(select(model).where(*where).order_by(model.id).limit(3))).all()
        results.append(dict(table=key,name=spec['display_name'],total=total,rows=[await readable(db,spec,row,user.school_id) for row in rows]))
    return results


@router.get('/{table}')
async def rows(table: str,db: DbSession,user: ExplorerAdmin,sort_by: str = '',sort_direction: Literal['asc','desc'] = 'asc',q: str = Query('',max_length=160),page: int = Query(1,ge=1),limit: int = Query(25,ge=1,le=100)):
    spec=config(table)
    model=spec['model']
    where=predicates(spec,user.school_id,q)
    total=await db.scalar(select(func.count()).select_from(model).where(*where))
    if sort_by and sort_by not in spec['visible_columns']:
        raise HTTPException(422,'Choose a visible sort column')
    column = getattr(model,sort_by) if sort_by else model.id
    if sort_by in spec['foreign']:
        foreign = spec['foreign'][sort_by]
        label = foreign.full_name if hasattr(foreign,'full_name') else foreign.name
        column = select(label).where(foreign.id==getattr(model,sort_by),foreign.school_id==user.school_id).correlate(model).scalar_subquery()
    records=(await db.scalars(select(model).where(*where).order_by(column.asc() if sort_direction=='asc' else column.desc(),model.id).offset((page-1)*limit).limit(limit))).all()
    return dict(total=total,rows=[await readable(db,spec,row,user.school_id) for row in records])


@router.patch('/{table}/{record_id}')
async def edit(table: str,record_id: uuid.UUID,payload: dict,db: DbSession,user: ExplorerAdmin):
    spec=config(table)
    model=spec['model']
    if not payload or set(payload)-set(spec['editable_columns']):
        raise HTTPException(422,'Only the displayed editable fields may be changed. Use the dedicated module for placements, payments, attendance and timetable changes.')
    await db.scalar(select(School).where(School.id==user.school_id).with_for_update())
    row=await db.scalar(select(model).where(model.id==record_id,model.school_id==user.school_id))
    if not row:
        raise HTTPException(404,'Record not found')
    if table=='admissions' and row.status=='FINAL_ENROLLED':
        raise HTTPException(409,'Enrolled admissions are locked; update the student record instead')
    payload={key:value.strip() if isinstance(value,str) else value for key,value in payload.items()}
    # Reuse the fee/session module services for their payment locks and date checks.
    try:
        if table=='fee_components':
            from app.modules.fees.router import save_component
            from app.modules.fees.schemas import ComponentInput
            values={key:getattr(row,key) for key in ComponentInput.model_fields}
            await save_component(ComponentInput.model_validate({**values,**payload}),db,user,item_id=row.id)
            return await readable(db,spec,row,user.school_id)
        if table=='sessions':
            from app.modules.core_setup.router import edit_session
            from app.modules.core_setup.schemas import SessionCreate
            values={key:getattr(row,key) for key in SessionCreate.model_fields}
            await edit_session(row.id,SessionCreate.model_validate({**values,**payload}),db,user)
            return await readable(db,spec,row,user.school_id)
    except ValidationError as exc:
        raise HTTPException(422,'Invalid field values: check names, amounts and date order') from exc
    for key,value in payload.items():
        definition=spec['editable_columns'][key]
        if definition['type']=='date':
            try:
                value=date.fromisoformat(value) if value else None
            except (ValueError,TypeError) as exc:
                raise HTTPException(422,'Enter a valid date') from exc
        elif definition['type']=='enum':
            if value == '' and definition.get('nullable'):
                value=None
            elif value not in definition['options']:
                raise HTTPException(422,'Choose a permitted option')
        elif definition['type']=='number':
            try:
                value=Decimal(str(value))
                if not value.is_finite() or value < definition.get('min',0):
                    raise ValueError()
            except (InvalidOperation,ValueError) as exc:
                raise HTTPException(422,'Enter a valid number') from exc
        elif not isinstance(value,str) or not value.strip() or len(value.strip())>definition['max_length'] or (key in {'full_name','guardian_name'} and len(value.strip())<2):
            raise HTTPException(422,f'{key.replace("_"," ")} must be valid text within {definition["max_length"]} characters')
        if isinstance(value,str):
            value=value.strip()
        setattr(row,key,value)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409,'This value conflicts with an existing school record') from exc
    await db.refresh(row)
    return await readable(db,spec,row,user.school_id)
