import asyncio
import io
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.comments import Comment
from sqlalchemy.exc import IntegrityError
from app.core.deps import DbSession, SchoolAdmin
from .layout import LAYOUTS
from .parsing import read_multipart, parse_files, fingerprint
from .validation import context, validate_rows
from .service import import_rows


async def migration_access(user: SchoolAdmin):
    if not user.school_id:
        raise HTTPException(403, "A school Global Admin account is required")


router = APIRouter(
    prefix="/migration",
    tags=["Data Migration"],
    dependencies=[Depends(migration_access)],
)


def template_bytes():
    book = Workbook()
    book.remove(book.active)
    for layout in LAYOUTS.values():
        sheet = book.create_sheet(layout.sheet)
        sheet.append(layout.headers)
        sheet.append(layout.example)
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for index, cell in enumerate(sheet[1]):
            cell.fill = PatternFill("solid", fgColor="0F766E")
            cell.font = Font(color="FFFFFF", bold=True)
            cell.alignment = Alignment(wrap_text=True)
            name = layout.headers[index]
            note = "Required. " if name in layout.required else "Optional. "
            if name in {"birth_date"}:
                note += "Use YYYY-MM-DD or an Excel date cell."
            elif name in {"staff_reference", "student_reference", "code"}:
                note += "Keep the existing identifier as text. Must be unique in this school."
            elif name == "opening_balance":
                note += "Unpaid balance carried into this session. Nonnegative INR, at most 2 decimal places. Blank means zero."
            elif name == "class_titles":
                note += "Comma-separated class titles from this workbook or existing school setup."
            elif name == "category":
                note += "CORE, ELECTIVE or ACTIVITY. Blank means CORE."
            elif name == "sex":
                note += "MALE, FEMALE or OTHER. Blank is allowed."
            elif name in {"mobile", "guardian_mobile", "emergency_phone"}:
                note += "Keep as text to preserve leading zeros and +."
            cell.comment = Comment(note, "CampusOS")
            sheet.column_dimensions[cell.column_letter].number_format = "@"
            sheet.column_dimensions[cell.column_letter].width = min(
                30, max(18, len(layout.headers[index]) + 3)
            )
        sheet.row_dimensions[1].height = 30
        for cell in sheet[2]:
            cell.number_format = "@"
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


@router.get("/template")
async def template(user: SchoolAdmin):
    return Response(
        await asyncio.to_thread(template_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="CampusOS-Migration-v1.xlsx"'
        },
    )


async def upload_data(request, user):
    fields, files = await read_multipart(request)
    try:
        session_id = uuid.UUID(fields.get("academic_session_id", ""))
    except ValueError as exc:
        raise HTTPException(422, "Choose a target academic session") from exc
    token = fingerprint(files, user.school_id, session_id)
    try:
        data = await asyncio.to_thread(parse_files, files)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return fields, session_id, token, data


@router.post("/validate")
async def validate(request: Request, db: DbSession, user: SchoolAdmin):
    _, session_id, token, data = await upload_data(request, user)
    _, tables = await context(db, user.school_id, session_id)
    _, report = validate_rows(data, tables)
    return {**report, "validation_key": token}


@router.post("/commit")
async def commit(request: Request, db: DbSession, user: SchoolAdmin):
    fields, session_id, token, data = await upload_data(request, user)
    if fields.get("validation_key") != token:
        raise HTTPException(
            409, "The files or target session changed. Validate again before importing"
        )
    if fields.get("skip_invalid", "false") not in {"true", "false"}:
        raise HTTPException(422, "Skip invalid rows must be true or false")
    try:
        request_id = uuid.UUID(fields.get("request_id", ""))
    except ValueError as exc:
        raise HTTPException(422, "An import request ID is required") from exc
    try:
        return await import_rows(
            db,
            user,
            session_id,
            request_id,
            token,
            fields.get("skip_invalid") == "true",
            data,
        )
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            409, "School data changed or contains a duplicate. Validate the files again"
        ) from exc
    except Exception:
        await db.rollback()
        raise
