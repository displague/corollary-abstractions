"""Bounded, typed expressions for a whole chat turn.

Before testing I expect every small integer and Boolean oracle case to
match, including repeated unary operators and alternating precedence.
I expect an invalid operand to reject the entire request even when it
cannot affect the Boolean answer. The reference has no external inputs.
"""

import operator
import re


_TOKENS = re.compile(r"[a-z0-9]+|[^ \t]")
_PREFIX = {"+": "u+", "-": "u-", "not": "not"}
_BINARY = {"or": 1, "and": 2, "+": 3, "-": 3, "*": 4, "/": 4}
_PRECEDENCE = {"(": 0, **_BINARY, "u+": 5, "u-": 5, "not": 5}
_ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.floordiv}
_LIMIT = 10**15


def _reduce(operators, values, minimum=1):
    """Reduce complete operations, stopping at a weaker operator or an open group."""
    while operators and _PRECEDENCE[operators[-1]] >= minimum:
        op = operators.pop()
        right = values.pop()
        if op == "not":
            if type(right) is not bool:
                return False
            result = not right
        elif op in ("u+", "u-"):
            if type(right) is not int:
                return False
            result = -right if op == "u-" else right
        else:
            left = values.pop()
            if op in ("and", "or"):
                if type(left) is not bool or type(right) is not bool:
                    return False
                result = (left and right) if op == "and" else (left or right)
            else:
                if type(left) is not int or type(right) is not int:
                    return False
                if op == "/" and (right == 0 or left % right):
                    return False
                result = _ARITHMETIC[op](left, right)
                if abs(result) > _LIMIT:
                    return False
        values.append(result)
    return True


def evaluate(raw: str) -> str | None:
    """Return a signed integer or Boolean as text, or None for an unsupported turn."""
    if not isinstance(raw, str) or len(raw) > 1024 or not raw.isascii():
        return None
    # Consume all non-space/tab characters, including unsupported punctuation.
    tokens = _TOKENS.findall(raw.lower())
    explicit = bool(tokens) and tokens[-1] in ("=", "?", "is")
    if explicit:
        tokens.pop()
    if not 1 <= len(tokens) <= 256:
        return None

    operators, values = [], []
    need_operand = True
    for token in tokens:
        if need_operand:
            if token == "(":
                operators.append(token)
                continue
            if token in _PREFIX:
                # Stacking prefixes without reducing makes them right-associative.
                operators.append(_PREFIX[token])
                explicit = True
                continue
            if token in ("true", "false"):
                values.append(token == "true")
            elif len(token) <= 12 and token.isdecimal():
                values.append(int(token))
            else:
                return None
            need_operand = False
        elif token == ")":
            if not _reduce(operators, values) or not operators:
                return None
            operators.pop()  # The matching open parenthesis.
        elif token in _BINARY:
            if not _reduce(operators, values, _BINARY[token]):
                return None
            operators.append(token)
            need_operand = True
            explicit = True
        else:
            return None

    if need_operand or not explicit or not _reduce(operators, values) or operators:
        return None
    return str(values[0])
