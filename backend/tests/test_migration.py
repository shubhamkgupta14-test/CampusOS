import io
import uuid
from types import SimpleNamespace
import pytest
import httpx
from openpyxl import load_workbook
from fastapi import HTTPException
from app.modules.migration.layout import LAYOUTS, MAX_FILE_BYTES
from app.modules.migration.parsing import parse_files, read_multipart, fingerprint
from app.modules.migration.router import template_bytes
from app.modules.migration.validation import validate_rows


def empty_tables():
    return {
        name: []
        for name in [
            "classes",
            "sections",
            "subjects",
            "teachers",
            "students",
            "enrollments",
        ]
    }


def example_data():
    return parse_files({"workbook": ("school.xlsx", template_bytes())})


def test_template_uses_own_vocabulary_and_all_four_dependency_sheets():
    raw = template_bytes()
    book = load_workbook(io.BytesIO(raw))
    assert book.sheetnames == [layout.sheet for layout in LAYOUTS.values()]
    assert (
        tuple(cell.value for cell in book.worksheets[0][1])
        == LAYOUTS["classes"].headers
    )
    assert book.worksheets[0]["A1"].fill.fgColor.rgb.endswith("0F766E")
    assert all(sheet.max_row == 2 for sheet in book)
    _, report = validate_rows(example_data(), empty_tables())
    assert report["valid_count"] == 4 and report["error_count"] == 0


def test_workbook_rejects_formulas_and_unknown_sheets():
    book = load_workbook(io.BytesIO(template_bytes()))
    book["Students & Dues"]["J2"] = "=1+2"
    raw = io.BytesIO()
    book.save(raw)
    with pytest.raises(ValueError, match="formulas"):
        parse_files({"workbook": ("school.xlsx", raw.getvalue())})
    with pytest.raises(ValueError, match="2 MB"):
        parse_files({"workbook": ("school.xlsx", b"x" * (MAX_FILE_BYTES + 1))})
    with pytest.raises(ValueError, match=".xlsx"):
        parse_files({"workbook": ("school.csv", b"test")})


def test_csv_is_entity_specific_utf8_and_header_checked():
    csv = "\ufefftitle,division,room_label,seat_limit\n5,A,101,40\n".encode()
    data = parse_files({"classes": ("classes.csv", csv)})
    assert data["classes"][0][1]["seat_limit"] == "40"
    with pytest.raises(ValueError, match="exact headers"):
        parse_files({"classes": ("classes.csv", b"class_name,section_name\n5,A")})


@pytest.mark.parametrize(
    "entity,field,value",
    [
        ("students", "birth_date", "21/07/2015"),
        ("students", "opening_balance", "-1"),
        ("students", "opening_balance", "NaN"),
        ("students", "opening_balance", "1.001"),
        ("students", "register_number", "0"),
        ("teachers", "birth_date", "2030-01-01"),
        ("teachers", "email_address", "bad email"),
        ("classes", "seat_limit", "0"),
    ],
)
def test_row_validation_reports_sheet_row_and_field(entity, field, value):
    data = example_data()
    data[entity][0][1][field] = value
    _, report = validate_rows(data, empty_tables())
    assert report["error_count"] > 0
    assert any(
        error["sheet"] == LAYOUTS[entity].sheet
        and error["row"] == 2
        and error["field"] == field
        for error in report["errors"]
    )


def test_invalid_upstream_rows_cannot_be_imported_as_downstream_references():
    data = example_data()
    data["classes"][0][1]["title"] = ""
    selected, report = validate_rows(data, empty_tables())
    assert not any(selected.values())
    assert report["valid_count"] == 0 and report["invalid_count"] == 4


def test_duplicate_identifiers_and_rolls_invalidate_all_conflicts():
    data = example_data()
    original = data["students"][0][1]
    data["students"].append((3, {**original}))
    selected, report = validate_rows(data, empty_tables())
    assert not selected["students"]
    assert {error["row"] for error in report["errors"]} == {2, 3}
    assert {error["field"] for error in report["errors"]} == {
        "student_reference",
        "register_number",
    }


def test_distinct_sections_can_share_a_class_and_roll_number():
    data = example_data()
    data["classes"].append((3, {**data["classes"][0][1], "division": "B"}))
    data["students"].append(
        (
            3,
            {
                **data["students"][0][1],
                "student_reference": "LEGACY-S-002",
                "division": "B",
            },
        )
    )
    selected, report = validate_rows(data, empty_tables())
    assert report["error_count"] == 0 and len(selected["students"]) == 2


def test_fingerprint_is_bound_to_school_session_and_exact_files():
    files = {"classes": ("a.csv", b"data")}
    school, session = uuid.uuid4(), uuid.uuid4()
    value = fingerprint(files, school, session)
    assert value != fingerprint(files, uuid.uuid4(), session)
    assert value != fingerprint(files, school, uuid.uuid4())
    assert value != fingerprint({"classes": ("a.csv", b"changed")}, school, session)


@pytest.mark.asyncio
async def test_multipart_parser_never_uses_disk_spooling(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Spreadsheets must not spool to disk")

    monkeypatch.setattr("tempfile.SpooledTemporaryFile", forbidden)
    file = b"title,division,room_label,seat_limit\n5,A,,40"
    request = httpx.Request(
        "POST",
        "https://migration.invalid",
        data={"academic_session_id": str(uuid.uuid4())},
        files={"classes": ("classes.csv", file, "text/csv")},
    )

    async def stream():
        raw = request.read()
        for index in range(0, len(raw), 7):
            yield raw[index : index + 7]

    fields, files = await read_multipart(
        SimpleNamespace(headers=request.headers, stream=stream)
    )
    assert "academic_session_id" in fields and files["classes"][1] == file


@pytest.mark.asyncio
@pytest.mark.parametrize("injected", [True, False])
async def test_multipart_rejects_oversized_or_injected_fields(injected):
    request = httpx.Request(
        "POST",
        "https://migration.invalid",
        data={"school_id": str(uuid.uuid4())} if injected else {},
        files={
            "classes": (
                "a.csv",
                b"test" if injected else b"x" * (MAX_FILE_BYTES + 1),
                "text/csv",
            )
        },
    )

    async def stream():
        yield request.read()

    with pytest.raises(HTTPException) as error:
        await read_multipart(SimpleNamespace(headers=request.headers, stream=stream))
    assert error.value.status_code == (422 if injected else 413)
