"""Property tests for the places where untrusted input meets parsing code.

Three kinds of input are not ours: filters written by the model, YAML and JSON written by agent makers,
and the environment address from configuration. Each test states the one promise that must hold for
any input at all.
"""

import urllib.parse
from pathlib import Path
from typing import Any

import pytest
import yaml
from hypothesis import given
from hypothesis import strategies as st

from microsoft_copilot_studio_metadata_mcp import decode, odata, server
from microsoft_copilot_studio_metadata_mcp.client import SourceError
from microsoft_copilot_studio_metadata_mcp.config import _DATAVERSE_SUFFIXES, Settings
from microsoft_copilot_studio_metadata_mcp.model import YAML_KINDS

ROW = {"name": "Alpha", "n": 1, "when": "2026-01-01T00:00:00Z", "pub": None, "flag": True}
FILTER_ATOMS = [
    "name", "n", "pub", "flag", " eq ", " ne ", " gt ", " le ", " and ", " or ", "not ", "(", ")", "'x'", "''",
    "1", "1.5", "null", "true", "contains(", "startswith(", "endswith(", ",", "'", "-", "2026-01-01T00:00:00Z",
]  # fmt: skip
filters = st.one_of(st.text(max_size=80), st.lists(st.sampled_from(FILTER_ATOMS), max_size=16).map("".join))

json_values = st.recursive(
    st.none() | st.booleans() | st.integers() | st.text(max_size=20),
    lambda inner: st.lists(inner, max_size=4) | st.dictionaries(st.text(max_size=12), inner, max_size=4),
    max_leaves=20,
)
KEYS = ["kind", "beginDialog", "actions", "action", "source", "instructions", "inputs", "conditions", "intent"]
shaped = st.recursive(
    st.none() | st.booleans() | st.integers() | st.text(max_size=20),
    lambda inner: st.lists(inner, max_size=4) | st.dictionaries(st.sampled_from(KEYS), inner, max_size=5),
    max_leaves=25,
)


@given(filters)
def test_a_filter_compiles_or_is_refused_and_never_crashes(text: str) -> None:
    try:
        predicate, columns = odata.compile_filter(text)
    except odata.FilterError:
        return
    assert isinstance(predicate(ROW), bool)
    assert all(odata.IDENT.match(c) for c in columns)


@given(st.text(max_size=80))
def test_select_and_orderby_only_admit_plain_column_names(text: str) -> None:
    for check in (lambda: odata.check_columns(text, "select"), lambda: [c for c, _ in odata.check_orderby(text)]):
        try:
            names = check()
        except odata.FilterError:
            continue
        assert all(odata.IDENT.match(n) for n in names)


@given(st.text(max_size=300), st.none() | st.integers(min_value=-1, max_value=30))
def test_decoding_any_text_never_raises(text: str, code: int | None) -> None:
    out = decode.decode_component({"data": text, "componenttype": code, "schemaname": text[:20]})
    assert isinstance(out["decoded"], bool)


@given(st.sampled_from(sorted(YAML_KINDS)), shaped)
def test_decoding_any_shape_of_a_known_kind_never_raises(kind: str, body: Any) -> None:
    doc = {**body, "kind": kind} if isinstance(body, dict) else {"kind": kind, "beginDialog": body, "action": body}
    out = decode.decode_component({"data": yaml.safe_dump(doc), "componenttype": 9})
    assert isinstance(out["decoded"], bool)


@pytest.mark.parametrize("text", ["a: 2000-13-40", "kind: AdaptiveDialog\nwhen: 2001-02-30 25:61:61", "- " * 3000, "[" * 5000])
def test_yaml_that_breaks_the_parser_is_reported_not_raised(text: str) -> None:
    assert decode.load_yaml(text) is None
    assert decode.decode_component({"data": text, "componenttype": 9})["decoded"] is False


def test_yaml_keys_that_are_not_text_do_not_break_the_answer() -> None:
    out = decode.decode_component({"data": "~: 1\n2: x\na: y\n", "componenttype": 9})  # found by the fuzzer
    assert out["decoded"] is False and out["top_level_keys"] == ["2", "None", "a"]


@given(json_values, json_values, json_values)
def test_agent_settings_decode_from_any_json(a: Any, b: Any, c: Any) -> None:
    row = {"configuration": a, "applicationmanifestinformation": b, "synchronizationstatus": c}
    assert isinstance(decode.decode_bot_settings(row), dict)
    assert isinstance(decode.load_json(str(a)), (dict, list, str, int, float, bool, type(None)))


@given(st.text(max_size=120))
def test_an_accepted_address_is_always_https_on_a_dataverse_host(url: str) -> None:
    try:
        settings = Settings.from_env({"DATAVERSE_URL": url})
    except RuntimeError:  # the only way to refuse: the server turns it into a configuration message
        return
    parts = urllib.parse.urlsplit(settings.url)
    assert parts.scheme == "https" and not parts.path and not parts.username
    assert (parts.hostname or "").endswith(_DATAVERSE_SUFFIXES)


@pytest.mark.parametrize("url", [
    "https://[", "https://[::1", "https://evil.example\\@contoso.crm4.dynamics.com", "https://a b.crm4.dynamics.com",
    "https://user:pw@contoso.crm4.dynamics.com", "https://contoso.crm4.dynamics.com:abc",
])  # fmt: skip
def test_odd_addresses_are_refused_as_configuration_errors(url: str) -> None:
    with pytest.raises(RuntimeError):
        Settings.from_env({"DATAVERSE_URL": url})


@given(st.text(max_size=140) | st.text(max_size=40).map(lambda stem: stem + ".json"))
def test_a_snapshot_name_is_never_a_path(name: str) -> None:
    folder = Path("snapshots")
    server._settings = Settings(url="https://contoso.crm4.dynamics.com", snapshot_dir=folder)
    try:
        path = server._snapshot_path(name)
    except SourceError:
        return
    finally:
        server.reset()
    assert path.parent == folder and path.name == name.strip() and path.name.endswith(".json")
