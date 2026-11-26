from fractions import Fraction
from pydantic import BaseModel
from llm import ask

calls = 0
tokens = 0


def ask_counted(prompt, schema):
    global calls, tokens
    r = ask(prompt, schema=schema, temperature=0.8)
    calls += 1
    tokens += r.in_tokens + r.out_tokens
    return r


def numbers_in(expr):
    numbers = []
    current = ""
    for ch in expr + " ":
        if ch.isdigit():
            current += ch
        elif current != "":
            numbers.append(int(current))
            current = ""
    return numbers


def is_correct(expr, vouchers):
    for ch in expr:
        if ch not in "0123456789+-*/() ":
            return False
    if "**" in expr:
        return False
    if sorted(numbers_in(expr)) != sorted(vouchers):
        return False
    try:
        result = eval(expr)
    except Exception:
        return False
    return round(result, 2) == 24


class Answer(BaseModel):
    expression: str


def direct(vouchers):
    prompt = (f"Use the numbers {vouchers}, each exactly once, with + - * / and parentheses, "
              "to make exactly 24. Reply with the expression only, e.g. (1 + 2) * 8.")
    r = ask_counted(prompt, Answer)
    if r.parsed is None:
        return ""
    return r.parsed.expression


class Op(BaseModel):
    a: str
    op: str
    b: str


class Proposals(BaseModel):
    ops: list[Op]


class Rating(BaseModel):
    rating: str


def show(nums):
    text = ""
    for x in nums:
        text += str(x) + ", "
    return text[:-2]


def compute(a, op, b):
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    if op == "*":
        return a * b
    if op == "/":
        return a / b
    return None


def propose(state):
    nums, path = state
    prompt = (f"Numbers left: {show(nums)}. Goal: reach 24. Propose 3 different next steps. "
              "Each step combines exactly two of the numbers with + - * or /.")
    r = ask_counted(prompt, Proposals)
    new_states = []
    if r.parsed is None:
        return new_states
    for o in r.parsed.ops[:3]:
        try:
            a = Fraction(o.a)
            b = Fraction(o.b)
            rest = list(nums)
            rest.remove(a)
            rest.remove(b)
            result = compute(a, o.op, b)
        except (ValueError, ZeroDivisionError):
            continue
        if result is None:
            continue
        new_states.append((rest + [result], path + [f"{a} {o.op} {b} = {result}"]))
    return new_states


def value(state):
    nums, path = state
    if len(nums) == 1:
        if nums[0] == 24:
            return 3
        return 0
    prompt = (f"Numbers: {show(nums)}. Can these numbers (each used once, + - * /) still make "
              "exactly 24? Answer sure, likely or impossible.")
    r = ask_counted(prompt, Rating)
    if r.parsed is None:
        return 0
    if r.parsed.rating == "sure":
        return 3
    if r.parsed.rating == "likely":
        return 2
    return 0


def search(vouchers):
    start = []
    for v in vouchers:
        start.append(Fraction(v))
    frontier = [(start, [])]

    for level in range(3):
        candidates = []
        for state in frontier:
            candidates += propose(state)

        candidates.sort(key=value, reverse=True)
        frontier = candidates[:3]

    for nums, path in frontier:
        if nums[0] == 24:
            return " ; ".join(path)
    return "no solution"


if __name__ == "__main__":
    for vouchers in ([4, 9, 10, 13], [1, 5, 5, 5]):
        calls = 0
        tokens = 0
        good = 0
        for i in range(5):
            expr = direct(vouchers)
            if is_correct(expr, vouchers):
                good += 1
            print(f"  direct {vouchers}: {expr}")
        print(f"DIRECT {vouchers}: {good}/5 correct, {calls} calls, {tokens} tokens")

        calls = 0
        tokens = 0
        result = search(vouchers)
        print(f"SEARCH {vouchers}: {result}, {calls} calls, {tokens} tokens\n")
