import subprocess
import sys
from pydantic import BaseModel
from llm import ask

TASK = """Write a Python function nights_between(check_in: str, check_out: str) -> int.
Dates are strings in the format YYYY-MM-DD. Return the number of hotel nights between them.
Raise ValueError if check_out is before check_in, or if a date is not in the format YYYY-MM-DD.
Use only the standard library. Return only the code."""

TESTS = """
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
"""


class Code(BaseModel):
    code: str


def run_tests(code):
    with open("candidate.py", "w") as f:
        f.write(code + "\n" + TESTS)
    try:
        r = subprocess.run([sys.executable, "candidate.py"], capture_output=True, text=True, timeout=10)
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT: the code ran for more than 10 seconds"
    return r.returncode == 0, r.stdout + r.stderr


def generate(prompt):
    r = ask(prompt, schema=Code, temperature=1.0)
    tokens = r.in_tokens + r.out_tokens
    if r.parsed is None:
        return "", tokens
    code = r.parsed.code.replace("```python", "").replace("```", "")
    return code, tokens


def plain_retries():
    tokens = 0
    for attempt in range(1, 4):
        code, t = generate(TASK)
        tokens += t
        passed, output = run_tests(code)
        if passed:
            return attempt, tokens, []
    return None, tokens, []


def with_lessons():
    tokens = 0
    lessons = []
    for attempt in range(1, 4):
        prompt = TASK
        if lessons:
            prompt += "\n\nLessons from your previous attempts:\n"
            for lesson in lessons:
                prompt += "- " + lesson + "\n"
        code, t = generate(prompt)
        tokens += t
        passed, output = run_tests(code)
        if passed:
            return attempt, tokens, lessons

        reflect = (f"Your code:\n{code}\n\nTest output:\n{output}\n\n"
                   "Why did it fail, and what will you change? Two sentences.")
        r = ask(reflect)
        tokens += r.in_tokens + r.out_tokens
        lessons.append(r.text.strip())
    return None, tokens, lessons


if __name__ == "__main__":
    for name, method in (("plain retries", plain_retries), ("with lessons", with_lessons)):
        print(f"\n== {name}")
        for run in range(5):
            attempts, tokens, lessons = method()
            print(f"  run {run + 1}: attempts = {attempts or 'FAILED'}, tokens = {tokens}")
            for lesson in lessons:
                print(f"     lesson: {lesson}")
