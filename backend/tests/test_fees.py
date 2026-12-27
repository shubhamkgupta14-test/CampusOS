from datetime import date
from decimal import Decimal
import uuid
import pytest
from pydantic import ValidationError
from app.modules.fees.calculations import session_months, fifo_allocate
from app.modules.fees.schemas import CollectionInput
from app.modules.fees.service import allocation_preview

def months(rate='150.00'):
    return [{**m, 'due': rate} for m in session_months(date(2026, 7, 1), date(2027, 6, 30))]

def test_fifo_exact_requested_example():
    result = fifo_allocate(Decimal('500.00'), months())
    assert [(r['label'], r['amount']) for r in result] == [('Jul', '150.00'), ('Aug', '150.00'), ('Sep', '150.00'), ('Oct', '50.00')]

def test_fifo_resumes_partial_month_and_preserves_paise():
    cells = months()
    for m in cells[:3]:
        m['due'] = '0.00'
    cells[3]['due'] = '100.00'
    assert fifo_allocate(Decimal('100.01'), cells) == [{'month_key': '2026-10', 'label': 'Oct', 'amount': '100.00'}, {'month_key': '2026-11', 'label': 'Nov', 'amount': '0.01'}]

def test_months_follow_actual_session_dates():
    assert session_months(date(2026, 10, 1), date(2026, 10, 31)) == [{'key': '2026-10', 'label': 'Oct'}]
    assert [m['key'] for m in session_months(date(2026, 12, 1), date(2027, 1, 31))] == ['2026-12', '2027-01']
    with pytest.raises(ValueError):
        session_months(date(2026, 7, 1), date(2027, 7, 31))

def test_overpayment_rejected_instead_of_silent_credit():
    with pytest.raises(ValueError):
        fifo_allocate(Decimal('1800.01'), months())

@pytest.mark.parametrize('value', ['-1', '0.001', 'NaN', 'Infinity'])
def test_invalid_money_rejected(value):
    with pytest.raises(ValidationError):
        CollectionInput(request_id=uuid.uuid4(), enrollment_id=uuid.uuid4(), tuition_amount=value)

def test_other_allocations_are_bounded_and_owned_by_structure():
    component = uuid.uuid4()
    payload = CollectionInput(request_id=uuid.uuid4(), enrollment_id=uuid.uuid4(), tuition_amount='0', other=[{'component_id': component, 'amount': '100.00'}])
    ledger = {'months': months(), 'monthly_component_id': str(uuid.uuid4()), 'other': [{'id': str(component), 'name': 'Exam', 'due': '50.00'}]}
    with pytest.raises(ValueError):
        allocation_preview(payload, ledger)
    ledger['other'] = []
    with pytest.raises(ValueError):
        allocation_preview(payload, ledger)

def test_duplicate_other_components_rejected():
    component = uuid.uuid4()
    with pytest.raises(ValidationError):
        CollectionInput(request_id=uuid.uuid4(), enrollment_id=uuid.uuid4(), other=[{'component_id': component, 'amount': '1'}, {'component_id': component, 'amount': '1'}])
