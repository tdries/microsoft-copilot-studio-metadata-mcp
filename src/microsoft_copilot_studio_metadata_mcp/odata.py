"""A small, safe subset of OData query options.

Used two ways: to validate what the ``query`` tool sends to Dataverse, and to evaluate the same
filter locally in snapshot mode so both modes answer the same question the same way.

Supported in $filter: eq ne gt ge lt le, and or not, parentheses, null, true/false, numbers,
'strings' ('' escapes a quote), and contains(), startswith(), endswith(). String comparison is
case insensitive, as in Dataverse.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

Row = dict[str, Any]
Predicate = Callable[[Row], bool]

IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_TOKEN = re.compile(
    r"\s*(?:(?P<str>'(?:[^']|'')*')|(?P<num>-?\d+(?:\.\d+)?(?![0-9A-Za-z-]))|(?P<lit>[0-9A-Za-z][0-9A-Za-z:.+-]*-[0-9A-Za-z:.+-]*)"
    r"|(?P<id>[A-Za-z_][A-Za-z0-9_]*)|(?P<p>[(),]))"
)
_OPS = {"eq", "ne", "gt", "ge", "lt", "le"}
_FUNCS = {"contains", "startswith", "endswith"}
_MAX_FILTER = 2000


class FilterError(ValueError):
    """The filter uses something outside the supported subset."""


def check_columns(value: str | None, what: str) -> list[str]:
    """Validate a comma separated column list ($select)."""
    if not value:
        return []
    cols = [c.strip() for c in value.split(",") if c.strip()]
    bad = [c for c in cols if not IDENT.match(c)]
    if bad:
        raise FilterError(f"{what}: '{bad[0]}' is not a column name. Use plain logical names, comma separated.")
    return cols


def check_orderby(value: str | None) -> list[tuple[str, bool]]:
    """Validate $orderby: 'col [asc|desc], ...'. Returns (column, descending)."""
    out: list[tuple[str, bool]] = []
    for part in (value or "").split(","):
        bits = part.split()
        if not bits:
            continue
        if not IDENT.match(bits[0]) or len(bits) > 2 or (len(bits) == 2 and bits[1].lower() not in ("asc", "desc")):
            raise FilterError(f"orderby: '{part.strip()}' is not valid. Use 'column' or 'column desc'.")
        out.append((bits[0], len(bits) == 2 and bits[1].lower() == "desc"))
    return out


def _tokens(text: str) -> list[tuple[str, Any]]:
    if len(text) > _MAX_FILTER:
        raise FilterError(f"filter is longer than {_MAX_FILTER} characters.")
    out: list[tuple[str, Any]] = []
    pos = 0
    while pos < len(text):
        if text[pos:].strip() == "":
            break
        m = _TOKEN.match(text, pos)
        if not m:
            raise FilterError(f"filter: cannot read near '{text[pos:pos + 20]}'.")
        pos = m.end()
        if m.group("str") is not None:
            out.append(("value", m.group("str")[1:-1].replace("''", "'")))
        elif m.group("num") is not None:
            n = m.group("num")
            out.append(("value", float(n) if "." in n else int(n)))
        elif m.group("lit") is not None:  # guid or datetime literal
            out.append(("value", m.group("lit")))
        elif m.group("id") is not None:
            word = m.group("id")
            low = word.lower()
            if low in ("and", "or", "not") or low in _OPS:
                out.append(("op", low))
            elif low in ("true", "false"):
                out.append(("value", low == "true"))
            elif low == "null":
                out.append(("value", None))
            elif low in _FUNCS:
                out.append(("func", low))
            else:
                out.append(("id", word))
        else:
            out.append(("p", m.group("p")))
    return out


def _norm(value: Any) -> Any:
    return value.lower() if isinstance(value, str) else value


def _compare(op: str, left: Any, right: Any) -> bool:
    left, right = _norm(left), _norm(right)
    if op == "eq":
        return bool(left == right)
    if op == "ne":
        return bool(left != right)
    if left is None or right is None:
        return False
    try:
        if op == "gt":
            return bool(left > right)
        if op == "ge":
            return bool(left >= right)
        if op == "lt":
            return bool(left < right)
        return bool(left <= right)
    except TypeError:
        return False


class _Parser:
    def __init__(self, tokens: list[tuple[str, Any]]) -> None:
        self.t = tokens
        self.i = 0
        self.columns: set[str] = set()

    def peek(self) -> tuple[str, Any]:
        return self.t[self.i] if self.i < len(self.t) else ("end", None)

    def take(self) -> tuple[str, Any]:
        tok = self.peek()
        self.i += 1
        return tok

    def expect(self, kind: str, value: Any = None) -> Any:
        k, v = self.take()
        if k != kind or (value is not None and v != value):
            raise FilterError(f"filter: expected {value or kind}, got '{v}'.")
        return v

    def parse(self) -> Predicate:
        pred = self.or_()
        if self.peek()[0] != "end":
            raise FilterError(f"filter: unexpected '{self.peek()[1]}'.")
        return pred

    def or_(self) -> Predicate:
        left = self.and_()
        while self.peek() == ("op", "or"):
            self.take()
            right = self.and_()
            left = (lambda a, b: lambda r: a(r) or b(r))(left, right)
        return left

    def and_(self) -> Predicate:
        left = self.not_()
        while self.peek() == ("op", "and"):
            self.take()
            right = self.not_()
            left = (lambda a, b: lambda r: a(r) and b(r))(left, right)
        return left

    def not_(self) -> Predicate:
        if self.peek() == ("op", "not"):
            self.take()
            inner = self.not_()
            return lambda r: not inner(r)
        return self.primary()

    def operand(self) -> Callable[[Row], Any]:
        kind, value = self.take()
        if kind == "id":
            self.columns.add(value)
            return lambda r: r.get(value)
        if kind == "value":
            return lambda r: value
        if kind == "end":
            raise FilterError("filter ends too early: a comparison needs a value, e.g. name eq 'x'.")
        raise FilterError(f"filter: expected a column or a value, got '{value}'.")

    def primary(self) -> Predicate:
        kind, value = self.peek()
        if (kind, value) == ("p", "("):
            self.take()
            inner = self.or_()
            self.expect("p", ")")
            return inner
        if kind == "func":
            self.take()
            self.expect("p", "(")
            column = self.expect("id")
            self.columns.add(column)
            self.expect("p", ",")
            needle = self.expect("value")
            self.expect("p", ")")
            if not isinstance(needle, str):
                raise FilterError(f"filter: {value}() needs a 'quoted string'.")
            n = needle.lower()

            def test(r: Row, column: str = column, fn: str = value, n: str = n) -> bool:
                hay = r.get(column)
                if not isinstance(hay, str):
                    return False
                hay = hay.lower()
                return n in hay if fn == "contains" else hay.startswith(n) if fn == "startswith" else hay.endswith(n)

            return test
        left = self.operand()
        k, op = self.take()
        if k != "op" or op not in _OPS:
            raise FilterError(f"filter: expected a comparison (eq ne gt ge lt le), got '{op}'.")
        right = self.operand()
        return lambda r: _compare(op, left(r), right(r))


def compile_filter(text: str | None) -> tuple[Predicate, set[str]]:
    """Return (predicate, columns used). An empty filter matches everything."""
    if not text or not text.strip():
        return (lambda r: True), set()
    parser = _Parser(_tokens(text))
    return parser.parse(), parser.columns


def apply(rows: list[Row], *, select: list[str], where: Predicate, orderby: list[tuple[str, bool]],
          top: int | None) -> list[Row]:
    out = [r for r in rows if where(r)]
    for column, descending in reversed(orderby):
        out.sort(key=lambda r: (r.get(column) is None, str(r.get(column) or "").lower()), reverse=descending)
    if top is not None:
        out = out[:top]
    if select:
        keep = set(select)
        out = [{k: v for k, v in r.items() if k in keep or (k.endswith("_label") and k[:-6] in keep)} for r in out]
    return out
