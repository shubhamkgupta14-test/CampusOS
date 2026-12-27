def check_digit(base_id: str) -> int:
    digits = [int(char) for char in base_id if char.isdigit()]
    total = 0
    for index, digit in enumerate(reversed(digits)):
        value = digit * 2 if index % 2 == 0 else digit
        total += value - 9 if value > 9 else value
    return (10 - (total % 10)) % 10


def make_human_id(school_code: str, role_code: str, year: int, sequence: int) -> str:
    base = f"{school_code.upper()}-{role_code}-{year % 100:02d}-{sequence:04d}"
    return f"{base}-{check_digit(base)}"


def valid_human_id(value: str) -> bool:
    base, separator, trailing = value.rpartition("-")
    return bool(separator and trailing.isdigit() and len(trailing) == 1 and check_digit(base) == int(trailing))
