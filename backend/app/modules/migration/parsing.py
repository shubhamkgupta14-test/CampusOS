"""Bounded, memory-only multipart, CSV and XLSX parsing. No UploadFile spooling."""

import csv
import hashlib
import io
import json
import zipfile
from datetime import date, datetime
from pathlib import PurePath

from fastapi import HTTPException
from openpyxl import load_workbook
from python_multipart import MultipartParser
from python_multipart.multipart import parse_options_header

from .layout import LAYOUTS, MAX_FILE_BYTES, MAX_REQUEST_BYTES, MAX_ROWS, key


async def read_multipart(request):
    kind, options = parse_options_header(request.headers.get("content-type", ""))
    boundary = options.get(b"boundary", b"")
    if kind != b"multipart/form-data" or not 1 <= len(boundary) <= 70:
        raise HTTPException(422, "Upload a multipart workbook or entity files")
    fields, files, part = {}, {}, {}
    header_name, header_value = bytearray(), bytearray()
    ended = False

    def begin():
        if len(fields) + len(files) >= 9:
            raise HTTPException(413, "Too many upload parts")
        part.clear()
        part.update(headers={}, data=bytearray())

    def header_field(data, start, end):
        header_name.extend(data[start:end])
        if len(header_name) > 256:
            raise HTTPException(413, "Upload header is too large")

    def header_content(data, start, end):
        header_value.extend(data[start:end])
        if len(header_value) > 4096:
            raise HTTPException(413, "Upload header is too large")

    def header_end():
        if len(part["headers"]) >= 8:
            raise HTTPException(413, "Too many upload headers")
        part["headers"][bytes(header_name).lower()] = bytes(header_value)
        header_name.clear()
        header_value.clear()

    def body(data, start, end):
        part["data"].extend(data[start:end])
        if len(part["data"]) > MAX_FILE_BYTES:
            raise HTTPException(413, "Each migration file must be at most 2 MB")

    def finish():
        disposition, params = parse_options_header(
            part["headers"].get(b"content-disposition", b"")
        )
        if disposition != b"form-data" or b"name" not in params:
            raise HTTPException(422, "Invalid upload part")
        name = params[b"name"].decode("utf-8")
        if name in fields or name in files:
            raise HTTPException(422, "Upload each entity or field only once")
        if b"filename" in params:
            if name not in {"workbook", *LAYOUTS} or len(files) >= 4:
                raise HTTPException(
                    422, "Use a workbook or the four named entity uploads"
                )
            files[name] = (params[b"filename"].decode("utf-8"), bytes(part["data"]))
        else:
            if (
                name
                not in {
                    "academic_session_id",
                    "request_id",
                    "validation_key",
                    "skip_invalid",
                }
                or len(part["data"]) > 128
            ):
                raise HTTPException(422, "Unknown or oversized migration field")
            fields[name] = bytes(part["data"]).decode("utf-8")

    def end():
        nonlocal ended
        ended = True

    parser = MultipartParser(
        boundary,
        {
            "on_part_begin": begin,
            "on_header_field": header_field,
            "on_header_value": header_content,
            "on_header_end": header_end,
            "on_part_data": body,
            "on_part_end": finish,
            "on_end": end,
        },
    )
    count = 0
    try:
        async for chunk in request.stream():
            count += len(chunk)
            if count > MAX_REQUEST_BYTES:
                raise HTTPException(413, "Migration request is too large")
            parser.write(chunk)
        parser.finalize()
    except HTTPException:
        raise
    except (ValueError, UnicodeError) as exc:
        raise HTTPException(422, "Malformed migration upload") from exc
    if not ended or not files or ("workbook" in files and len(files) != 1):
        raise HTTPException(422, "Choose one workbook or individual entity files")
    return fields, files


def fingerprint(files, school_id, session_id):
    digest = hashlib.sha256(str(school_id).encode() + str(session_id).encode())
    for name, (filename, raw) in sorted(files.items()):
        digest.update(json.dumps([name, filename, len(raw)]).encode())
        digest.update(raw)
    return digest.hexdigest()


def text(value):
    if value is None:
        return ""
    if isinstance(value, (datetime, date)):
        return (
            value.date().isoformat()
            if isinstance(value, datetime)
            else value.isoformat()
        )
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def read_rows(entity, iterator):
    layout = LAYOUTS[entity]
    header = next(iterator, None)
    if header is None:
        raise ValueError(f"{layout.sheet}: missing header row")
    headers = [key(value) for value in header]
    while headers and not headers[-1]:
        headers.pop()
    if len(headers) != len(set(headers)) or set(headers) != set(layout.headers):
        raise ValueError(f"{layout.sheet}: use the exact headers from the template")
    rows = []
    for number, values in enumerate(iterator, 2):
        if not any(value is not None and str(value).strip() for value in values):
            continue
        if number > MAX_ROWS + 1:
            raise ValueError("A sheet can contain at most 10,000 rows")
        if len(values) > len(headers) and any(values[len(headers) :]):
            raise ValueError(
                f"{layout.sheet}: unexpected extra columns at row {number}"
            )
        row = {
            name: text(values[index]) if index < len(values) else ""
            for index, name in enumerate(headers)
        }
        if any(len(value) > 2000 for value in row.values()):
            raise ValueError(f"{layout.sheet}: cell text is too long at row {number}")
        rows.append((number, row))
    return rows


def xlsx_sheets(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        if (
            len(entries) > 256
            or sum(item.file_size for item in entries) > 30 * 1024 * 1024
            or len({item.filename for item in entries}) != len(entries)
        ):
            raise ValueError("Workbook expands beyond the supported limit")
        if any("vbaproject" in item.filename.casefold() for item in entries):
            raise ValueError("Macro-enabled workbooks are not supported")
    return load_workbook(
        io.BytesIO(raw), read_only=True, data_only=False, keep_links=False
    )


def worksheet_rows(sheet):
    sheet.reset_dimensions()
    for number, row in enumerate(sheet.iter_rows(), 1):
        if number > MAX_ROWS + 1 or len(row) > 64:
            raise ValueError("Workbook dimensions exceed the supported limit")
        if any(cell.data_type in {"f", "e"} for cell in row):
            raise ValueError(
                f"{sheet.title}: formulas and Excel errors are not allowed (row {number})"
            )
        yield [cell.value for cell in row]


def parse_files(files):
    result = {name: [] for name in LAYOUTS}
    try:
        for entity, (filename, raw) in files.items():
            suffix = PurePath(filename).suffix.lower()
            if not raw or len(raw) > MAX_FILE_BYTES:
                raise ValueError("Choose non-empty files up to 2 MB")
            if entity == "workbook" and suffix != ".xlsx":
                raise ValueError("The combined workbook must use .xlsx")
            if suffix == ".csv" and entity in LAYOUTS:
                result[entity] = read_rows(
                    entity, iter(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
                )
            elif suffix == ".xlsx":
                workbook = xlsx_sheets(raw)
                try:
                    if entity == "workbook":
                        expected = {layout.sheet for layout in LAYOUTS.values()}
                        if set(workbook.sheetnames) != expected:
                            raise ValueError(
                                "The combined workbook must contain the four template sheets only"
                            )
                        for name, layout in LAYOUTS.items():
                            result[name] = read_rows(
                                name, iter(worksheet_rows(workbook[layout.sheet]))
                            )
                    else:
                        if len(workbook.sheetnames) != 1:
                            raise ValueError(
                                "An individual entity workbook must contain one sheet"
                            )
                        result[entity] = read_rows(
                            entity, iter(worksheet_rows(workbook.active))
                        )
                finally:
                    workbook.close()
            else:
                raise ValueError("Use .csv or .xlsx files")
    except (HTTPException, ValueError):
        raise
    except Exception as exc:
        raise ValueError(
            "The spreadsheet could not be read; use the current template and UTF-8 CSV"
        ) from exc
    if not any(result.values()):
        raise ValueError("The upload has no data rows")
    return result
