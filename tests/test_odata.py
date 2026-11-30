import pytest

from microsoft_copilot_studio_metadata_mcp import odata

ROWS = [
    {
        "name": "Alpha",
        "n": 1,
        "when": "2026-01-01T00:00:00Z",
        "pub": None,
        "flag": True,
        "id": "aa11bb22-0000-0000-0000-000000000001",
    },
    {
        "name": "beta test",
        "n": 5,
        "when": "2026-06-01T00:00:00Z",
        "pub": "2026-06-02T00:00:00Z",
        "flag": False,
        "id": "cc11bb22-0000-0000-0000-000000000002",
    },
    {
        "name": "It's gamma",
        "n": 9,
        "when": "2025-06-01T00:00:00Z",
        "pub": None,
        "flag": True,
        "id": "1c11bb22-0000-0000-0000-000000000003",
    },
]


def run(f: str) -> list[str]:
    where, _ = odata.compile_filter(f)
    return [r["name"] for r in ROWS if where(r)]


@pytest.mark.parametrize(
    ("f", "expected"),
    [
        ("", ["Alpha", "beta test", "It's gamma"]),
        ("n eq 5", ["beta test"]),
        ("n gt 1 and n lt 9", ["beta test"]),
        ("n eq 1 or n eq 9", ["Alpha", "It's gamma"]),
        ("not (n eq 1)", ["beta test", "It's gamma"]),
        ("pub eq null", ["Alpha", "It's gamma"]),
        ("pub ne null", ["beta test"]),
        ("flag eq true", ["Alpha", "It's gamma"]),
        ("name eq 'ALPHA'", ["Alpha"]),
        ("contains(name,'TEST')", ["beta test"]),
        ("startswith(name,'it''s')", ["It's gamma"]),
        ("endswith(name,'gamma') or n eq 1", ["Alpha", "It's gamma"]),
        ("when gt 2026-03-01T00:00:00Z", ["beta test"]),
        ("id eq cc11bb22-0000-0000-0000-000000000002", ["beta test"]),
        ("id eq 1c11bb22-0000-0000-0000-000000000003", ["It's gamma"]),
        ("(n eq 1 or n eq 5) and flag eq true", ["Alpha"]),
    ],
)
def test_filters(f: str, expected: list[str]) -> None:
    assert run(f) == expected


@pytest.mark.parametrize("f", ["name eq", "n ?? 3", "contains(name, 5)", "(n eq 1", "n eq 1 extra", "name like 'a'", "x" * 3000])
def test_bad_filters(f: str) -> None:
    with pytest.raises(odata.FilterError):
        odata.compile_filter(f)


def test_columns_and_orderby() -> None:
    assert odata.check_columns("name, n", "select") == ["name", "n"]
    with pytest.raises(odata.FilterError):
        odata.check_columns("name;drop", "select")
    with pytest.raises(odata.FilterError):
        odata.check_columns("name($expand=x)", "select")
    assert odata.check_orderby("n desc, name") == [("n", True), ("name", False)]
    with pytest.raises(odata.FilterError):
        odata.check_orderby("n sideways")


def test_apply_orders_selects_and_keeps_labels() -> None:
    rows = [{"a": 2, "b": "x", "a_label": "two"}, {"a": 1, "b": "y", "a_label": "one"}]
    out = odata.apply(rows, select=["a"], where=lambda r: True, orderby=[("a", False)], top=1)
    assert out == [{"a": 1, "a_label": "one"}]
