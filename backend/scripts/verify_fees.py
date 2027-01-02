"""Verify the Basic Fees ledger using isolated tenants; remove them afterwards."""

import asyncio
import uuid
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from fastapi import HTTPException
from sqlalchemy import select, delete, func
from app import models  # noqa: F401
from app.core.db import SessionLocal, engine
from app.modules.root.models import School, SchoolModule
from app.modules.admissions.models import Student
from app.modules.admissions.router import remove_student
from app.modules.core_setup.models import AcademicSession, SchoolClass
from app.modules.core_setup.router import edit_session
from app.modules.core_setup.schemas import SessionCreate
from app.modules.enrollments.models import StudentEnrollment
from app.modules.fees.models import FeePayment, FeePaymentAllocation
from app.modules.fees.schemas import ComponentInput, CollectionInput
from app.modules.fees.router import (
    create_component,
    update_component,
    delete_component,
    payment,
    register,
    lookup,
    get_receipt,
    require_fees,
)
import httpx


async def main():
    school_id, foreign_id = uuid.uuid4(), uuid.uuid4()
    user = SimpleNamespace(
        school_id=school_id,
        id=None,
        role="GLOBAL_ADMIN",
        full_name="Verification office",
        email="office@example.com",
    )
    foreign_user = SimpleNamespace(school_id=foreign_id)
    async with SessionLocal() as db:
        try:
            db.add_all(
                [
                    School(
                        id=identifier,
                        school_code=f"FEE-{uuid.uuid4().hex[:7]}",
                        name="Fee verification",
                        bundle_code="BASIC",
                        theme_config={},
                    )
                    for identifier in [school_id, foreign_id]
                ]
            )
            await db.flush()
            db.add(SchoolModule(school_id=school_id, module_code="FEES_BASIC"))
            current = AcademicSession(
                school_id=school_id,
                name="Jul–Jun",
                start_date=date(2026, 7, 1),
                end_date=date(2027, 6, 30),
                is_active=True,
            )
            old = AcademicSession(
                school_id=school_id,
                name="Previous October",
                start_date=date(2025, 10, 1),
                end_date=date(2025, 10, 31),
            )
            grade = SchoolClass(school_id=school_id, name="5")
            db.add_all([current, old, grade])
            await db.flush()
            alice = Student(
                school_id=school_id,
                admission_no="VERIFY-ALICE",
                full_name="Alice Example",
                gender="OTHER",
                dob=date(2015, 1, 1),
                guardian_name="Guardian",
                guardian_phone="1234567890",
            )
            bob = Student(
                school_id=school_id,
                admission_no="VERIFY-BOB",
                full_name="Bob Example",
                gender="OTHER",
                dob=date(2015, 1, 1),
                guardian_name="Guardian",
                guardian_phone="1234567890",
            )
            db.add_all([alice, bob])
            await db.flush()
            a = StudentEnrollment(
                school_id=school_id,
                student_id=alice.id,
                academic_session_id=current.id,
                class_id=grade.id,
                roll_no=1,
                status="ACTIVE",
            )
            b = StudentEnrollment(
                school_id=school_id,
                student_id=bob.id,
                academic_session_id=current.id,
                class_id=grade.id,
                roll_no=2,
                status="ACTIVE",
            )
            previous = StudentEnrollment(
                school_id=school_id,
                student_id=alice.id,
                academic_session_id=old.id,
                class_id=grade.id,
                roll_no=1,
                status="ACTIVE",
            )
            db.add_all([a, b, previous])
            await db.commit()
            current_id, old_id, grade_id, alice_id, a_id, b_id, previous_id = (
                current.id,
                old.id,
                grade.id,
                alice.id,
                a.id,
                b.id,
                previous.id,
            )
            await require_fees(db, user)
            try:
                await require_fees(db, foreign_user)
                raise AssertionError("Disabled fee module accepted")
            except HTTPException as exc:
                assert exc.status_code == 403
            monthly = await create_component(
                ComponentInput(
                    academic_session_id=current_id,
                    class_id=grade_id,
                    name="Tuition",
                    kind="MONTHLY",
                    amount="150",
                ),
                db,
                user,
            )
            exam = await create_component(
                ComponentInput(
                    academic_session_id=current_id,
                    class_id=grade_id,
                    name="Exam",
                    kind="OTHER",
                    amount="300",
                ),
                db,
                user,
            )
            await create_component(
                ComponentInput(
                    academic_session_id=current_id,
                    class_id=grade_id,
                    name="Books",
                    kind="OTHER",
                    amount="500",
                ),
                db,
                user,
            )
            await create_component(
                ComponentInput(
                    academic_session_id=old_id,
                    class_id=grade_id,
                    name="Tuition",
                    kind="MONTHLY",
                    amount="100",
                ),
                db,
                user,
            )
            data = await register(db, user, current_id)
            row = next(r for r in data if r["student_id"] == str(alice_id))
            assert (
                row["previous_due"] == "100.00"
                and row["session_fees"] == "2600.00"
                and row["due"] == "2700.00"
            )
            first = CollectionInput(
                request_id=uuid.uuid4(),
                enrollment_id=a_id,
                tuition_amount="500",
                other=[{"component_id": exam["id"], "amount": "100"}],
            )
            receipt = await payment(first, db, user)
            assert receipt["amount"] == "600.00"
            assert [
                (line["label"], line["amount"]) for line in receipt["lines"][:4]
            ] == [
                ("Jul", "150.00"),
                ("Aug", "150.00"),
                ("Sep", "150.00"),
                ("Oct", "50.00"),
            ]
            repeated = await payment(first, db, user)
            assert repeated["id"] == receipt["id"]
            try:
                await payment(
                    first.model_copy(update={"tuition_amount": Decimal("501")}),
                    db,
                    user,
                )
                raise AssertionError(
                    "Idempotency request was reused with changed details"
                )
            except HTTPException as exc:
                assert exc.status_code == 409
            second = await payment(
                CollectionInput(
                    request_id=uuid.uuid4(), enrollment_id=a_id, tuition_amount="100"
                ),
                db,
                user,
            )
            assert (
                len(second["lines"]) == 1
                and second["lines"][0]["month_key"] == "2026-10"
                and second["lines"][0]["amount"] == "100.00"
            )
            before = await db.scalar(
                select(func.count())
                .select_from(FeePayment)
                .where(FeePayment.school_id == school_id)
            )
            for invalid in [
                CollectionInput(
                    request_id=uuid.uuid4(), enrollment_id=a_id, tuition_amount="9999"
                ),
                CollectionInput(
                    request_id=uuid.uuid4(),
                    enrollment_id=a_id,
                    tuition_amount="10",
                    other=[{"component_id": uuid.uuid4(), "amount": "1"}],
                ),
            ]:
                try:
                    await payment(invalid, db, user)
                    raise AssertionError("Invalid payment accepted")
                except HTTPException as exc:
                    assert exc.status_code == 400
            assert (
                await db.scalar(
                    select(func.count())
                    .select_from(FeePayment)
                    .where(FeePayment.school_id == school_id)
                )
                == before
            )

            async def concurrent(payload):
                async with SessionLocal() as session:
                    try:
                        return await payment(payload, session, user)
                    except HTTPException as exc:
                        return exc.status_code

            same = CollectionInput(
                request_id=uuid.uuid4(), enrollment_id=b_id, tuition_amount="800"
            )
            pair = await asyncio.gather(concurrent(same), concurrent(same))
            assert pair[0]["id"] == pair[1]["id"]
            race = await asyncio.gather(
                *[
                    concurrent(
                        CollectionInput(
                            request_id=uuid.uuid4(),
                            enrollment_id=b_id,
                            tuition_amount="1000",
                        )
                    )
                    for _ in range(2)
                ]
            )
            assert sum(isinstance(item, dict) for item in race) == 1 and 400 in race
            await payment(
                CollectionInput(
                    request_id=uuid.uuid4(),
                    enrollment_id=previous_id,
                    tuition_amount="100",
                ),
                db,
                user,
            )
            refreshed = await lookup(db, user, "verify-alice")
            current_row = next(
                r for r in refreshed["history"] if r["enrollment_id"] == str(a_id)
            )
            assert (
                current_row["previous_due"] == "0.00"
                and current_row["total_collected"] == "700.00"
                and current_row["session_due"] == "1900.00"
            )
            allocations = await db.scalar(
                select(func.sum(FeePaymentAllocation.amount)).where(
                    FeePaymentAllocation.school_id == school_id
                )
            )
            received = await db.scalar(
                select(func.sum(FeePayment.amount)).where(
                    FeePayment.school_id == school_id
                )
            )
            assert allocations == received == Decimal("2600.00")
            for operation in [
                lambda: update_component(
                    uuid.UUID(monthly["id"]),
                    ComponentInput(
                        academic_session_id=current_id,
                        class_id=grade_id,
                        name="Tuition",
                        kind="MONTHLY",
                        amount="200",
                    ),
                    db,
                    user,
                ),
                lambda: delete_component(uuid.UUID(monthly["id"]), db, user),
                lambda: remove_student(alice_id, db, user),
                lambda: edit_session(
                    current_id,
                    SessionCreate(
                        name="Changed",
                        start_date=date(2026, 8, 1),
                        end_date=date(2027, 6, 30),
                    ),
                    db,
                    user,
                ),
            ]:
                try:
                    await operation()
                    raise AssertionError(
                        "A paid structure/history was changed or deleted"
                    )
                except HTTPException as exc:
                    assert exc.status_code == 409
            for operation in [
                lambda: get_receipt(uuid.UUID(receipt["id"]), db, foreign_user),
                lambda: lookup(db, foreign_user, "VERIFY-ALICE"),
                lambda: register(db, foreign_user, current_id),
                lambda: payment(
                    CollectionInput(
                        request_id=uuid.uuid4(), enrollment_id=a_id, tuition_amount="1"
                    ),
                    db,
                    foreign_user,
                ),
            ]:
                try:
                    await operation()
                    raise AssertionError("Cross-tenant fee access accepted")
                except HTTPException as exc:
                    assert exc.status_code == 404
            alice = await db.get(Student, alice_id)
            alice.full_name = "Renamed Student"
            await db.commit()
            assert (await get_receipt(uuid.UUID(receipt["id"]), db, user))[
                "student_name"
            ] == "Alice Example"
            # Exercise JSON serialization, the actual role/module dependencies and validation through ASGI.
            from app.main import app
            from app.core.db import get_db
            from app.core.deps import get_current_user
            from app.core.config import get_settings

            async def override_db():
                yield db

            async def override_user():
                return user

            old_overrides = app.dependency_overrides.copy()
            app.dependency_overrides[get_db] = override_db
            app.dependency_overrides[get_current_user] = override_user
            user.role = "GLOBAL_ADMIN"
            try:
                settings = get_settings()
                async with httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=app),
                    base_url=f"http://{settings.backend_host}:{settings.backend_port}",
                ) as client:
                    response = await client.get(
                        "/api/v1/school/fees/register",
                        params={"academic_session_id": str(current_id)},
                    )
                    assert response.status_code == 200 and len(response.json()) == 2
                    response = await client.get(
                        f"/api/v1/school/fees/receipts/{receipt['id']}"
                    )
                    assert (
                        response.status_code == 200
                        and response.json()["amount"] == "600.00"
                    )
                    response = await client.post(
                        "/api/v1/school/fees/payments",
                        json={
                            "request_id": str(uuid.uuid4()),
                            "enrollment_id": str(a_id),
                            "tuition_amount": "-1",
                        },
                    )
                    assert response.status_code == 422
                    user.role = "ROOT"
                    assert (
                        await client.get(
                            "/api/v1/school/fees/register",
                            params={"academic_session_id": str(current_id)},
                        )
                    ).status_code == 403
                    user.role = "GLOBAL_ADMIN"
                    user.school_id = foreign_id
                    assert (
                        await client.get(
                            "/api/v1/school/fees/register",
                            params={"academic_session_id": str(current_id)},
                        )
                    ).status_code == 403
            finally:
                app.dependency_overrides.clear()
                app.dependency_overrides.update(old_overrides)
                user.school_id = school_id
            # Discounts settle fees without inflating receipts or dashboard cash totals.
            from app.modules.certificates.models import Certificate
            from app.modules.certificates.router import (
                IssueCertificate,
                issue_certificate,
            )

            db.add(SchoolModule(school_id=school_id, module_code="CERTIFICATES"))
            await db.commit()
            no_dues_payload = IssueCertificate(
                request_id=uuid.uuid4(),
                recipient_type="STUDENT",
                student_id=alice_id,
                academic_session_id=current_id,
                certificate_type="NO_DUES",
            )
            try:
                await issue_certificate(no_dues_payload, db, user)
                raise AssertionError("No Dues issued with outstanding fees")
            except HTTPException as exc:
                assert exc.status_code == 409
                assert exc.detail["code"] == "NO_DUES_PENDING_FEES"
                assert (
                    exc.detail["previous_due"] == "0.00"
                    and exc.detail["total_due"] == "1900.00"
                )
                assert all(
                    float(m["due"]) > 0
                    for session in exc.detail["sessions"]
                    for m in session["months"]
                )
            await db.rollback()
            history = (await lookup(db, user, "VERIFY-ALICE"))["history"]
            remaining = next(r for r in history if r["enrollment_id"] == str(a_id))
            settle = CollectionInput(
                request_id=uuid.uuid4(),
                enrollment_id=a_id,
                tuition_amount=sum(
                    (Decimal(m["due"]) for m in remaining["months"]), Decimal("0")
                ),
                other=[
                    {"component_id": c["id"], "amount": c["due"]}
                    for c in remaining["other"]
                    if Decimal(c["due"]) > 0
                ],
                discount_amount="5",
                discount_reason="Small balance waived",
            )
            original_due = Decimal(remaining["session_due"])
            discounted_pair = await asyncio.gather(
                concurrent(settle), concurrent(settle)
            )
            assert discounted_pair[0]["id"] == discounted_pair[1]["id"]
            result = discounted_pair[0]
            assert Decimal(result["amount"]) == original_due - 5
            assert (
                result["discount_amount"] == "5.00"
                and result["discount_reason"] == "Small balance waived"
            )
            assert sum(Decimal(line["amount"]) for line in result["lines"]) == Decimal(
                result["amount"]
            )
            assert sum(
                Decimal(line["discount_amount"]) for line in result["lines"]
            ) == Decimal("5")
            assert (await payment(settle, db, user))["id"] == result["id"]
            current = (await lookup(db, user, "VERIFY-ALICE"))["history"][-1]
            assert (
                current["session_due"] == "0.00" and current["total_discount"] == "5.00"
            )
            issued = await issue_certificate(no_dues_payload, db, user)
            assert issued["certificate_type"] == "NO_DUES"
            assert len(issued["snapshot_data"]["clearance_sessions"]) == 2
            proof = await db.scalar(
                select(Certificate).where(
                    Certificate.school_id == school_id,
                    Certificate.certificate_no == result["receipt_no"],
                )
            )
            proof_id = str(proof.id)
            assert proof.snapshot_data["fee_receipt"]["amount"] == result["amount"]
            assert proof.snapshot_data["fee_receipt"]["lines"] == result["lines"]
            payment_count = await db.scalar(
                select(func.count())
                .select_from(FeePayment)
                .where(FeePayment.school_id == school_id)
            )
            proof_count = await db.scalar(
                select(func.count())
                .select_from(Certificate)
                .where(
                    Certificate.school_id == school_id,
                    Certificate.certificate_type == "FEE_RECEIPT",
                )
            )
            assert proof_count == payment_count
            from app.modules.certificates import receipts as receipt_store

            original_save = receipt_store.save_receipt_certificate

            async def rejected_document(*args, **kwargs):
                raise RuntimeError("Synthetic receipt storage failure")

            before_failure = await db.scalar(
                select(func.count())
                .select_from(FeePayment)
                .where(FeePayment.school_id == school_id)
            )
            receipt_store.save_receipt_certificate = rejected_document
            try:
                try:
                    await payment(
                        CollectionInput(
                            request_id=uuid.uuid4(),
                            enrollment_id=b_id,
                            other=[{"component_id": exam["id"], "amount": "1"}],
                        ),
                        db,
                        user,
                    )
                    raise AssertionError(
                        "Payment committed without its receipt document"
                    )
                except RuntimeError as exc:
                    assert str(exc) == "Synthetic receipt storage failure"
            finally:
                receipt_store.save_receipt_certificate = original_save
            assert (
                await db.scalar(
                    select(func.count())
                    .select_from(FeePayment)
                    .where(FeePayment.school_id == school_id)
                )
                == before_failure
            )
            # A pure discount remains a zero-cash adjustment with a real allocation.
            small = await payment(
                CollectionInput(
                    request_id=uuid.uuid4(),
                    enrollment_id=b_id,
                    other=[{"component_id": exam["id"], "amount": "5"}],
                    discount_amount="5",
                    discount_reason="Minor balance waiver",
                ),
                db,
                user,
            )
            assert small["amount"] == "0.00" and small["discount_amount"] == "5.00"
            app.dependency_overrides[get_db] = override_db
            app.dependency_overrides[get_current_user] = override_user
            try:
                async with httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=app),
                    base_url=f"http://{settings.backend_host}:{settings.backend_port}",
                ) as client:
                    for role in ['OFFICE_CLERK', 'ACADEMIC_CONTROLLER']:
                        user.role = role
                        listed = await client.get('/api/v1/school/certificates')
                        assert listed.status_code == 200 and any(row['certificate_type']=='FEE_RECEIPT' for row in listed.json())
                        assert (await client.get('/api/v1/school/certificates/'+proof_id)).status_code == 200
                    user.role = 'CLASS_TEACHER'
                    assert all(row['certificate_type']=='REPORT_CARD' for row in (await client.get('/api/v1/school/certificates')).json())
                    assert (await client.get('/api/v1/school/certificates/'+proof_id)).status_code == 403
                    assert (await client.get(f'/api/v1/school/students/{alice_id}/documents/{proof_id}')).status_code == 403
                    user.role = "VIEWER"
                    assert (
                        await client.get("/api/v1/school/certificates/" + proof_id)
                    ).status_code == 200
                    assert (
                        await client.post(
                            "/api/v1/school/fees/payments",
                            json=settle.model_dump(mode="json"),
                        )
                    ).status_code == 403
                    user.role = "FEE_COLLECTOR"
                    assert (
                        await client.get("/api/v1/school/fees/receipts/" + result["id"])
                    ).status_code == 200
                    assert (
                        await client.get("/api/v1/school/certificates/" + proof_id)
                    ).status_code == 200
            finally:
                app.dependency_overrides.clear()
                app.dependency_overrides.update(old_overrides)
                user.role = "GLOBAL_ADMIN"
            print(
                "PASS: discounts/zero-cash adjustments/No Dues/receipt documents and role isolation, FIFO, partials/Other/prior dues, idempotent/concurrent collection, overpayment rejection, conserved allocation totals, immutable receipts, history protection, tenant isolation, API role/module/validation checks"
            )
        finally:
            await db.rollback()
            await db.execute(
                delete(School).where(School.id.in_([school_id, foreign_id]))
            )
            await db.commit()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
