from datetime import date
from decimal import Decimal

ZERO = Decimal('0.00')
MONTH_LABELS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
REGISTER_MONTHS = ['Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun']

def money(value):
    return format(Decimal(value).quantize(Decimal('0.01')), '.2f')

def session_months(start: date, end: date):
    current = date(start.year, start.month, 1)
    months = []
    while current <= end:
        months.append({'key': current.strftime('%Y-%m'), 'label': MONTH_LABELS[current.month - 1]})
        current = date(current.year + (current.month == 12), current.month % 12 + 1, 1)
    if len(months) > 12:
        raise ValueError('Basic fee sessions must cover at most 12 calendar months')
    return months

def fifo_allocate(amount: Decimal, months):
    remaining = amount
    result = []
    for month in months:
        allocation = min(remaining, Decimal(month['due']))
        if allocation > ZERO:
            result.append({'month_key': month['key'], 'label': month['label'], 'amount': money(allocation)})
            remaining -= allocation
    if remaining > ZERO:
        raise ValueError('Tuition amount exceeds outstanding monthly fees')
    return result
