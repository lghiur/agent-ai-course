from datetime import datetime

def nights_between(check_in: str, check_out: str) -> int:
    try:
        d1 = datetime.strptime(check_in, '%Y-%m-%d')
        d2 = datetime.strptime(check_out, '%Y-%m-%d')
    except ValueError:
        raise ValueError('Dates must be in the format YYYY-MM-DD')
    
    delta = d2 - d1
    if delta.days < 0:
        raise ValueError('check_out cannot be before check_in')
    
    return delta.days

def expect_error(a, b):
    try:
        nights_between(a, b)
    except ValueError:
        return
    raise AssertionError(f"no ValueError for {a} -> {b}")

assert nights_between("2025-05-12", "2025-05-12") == 0, "same day"
assert nights_between("2025-01-31", "2025-02-02") == 2, "across a month end"
assert nights_between("2024-12-30", "2025-01-02") == 3, "across a year end"
assert nights_between("2024-02-28", "2024-03-01") == 2, "leap year"
expect_error("2025-05-12", "2025-05-10")
expect_error("12/05/2025", "2025-05-14")
print("ALL TESTS PASSED")
