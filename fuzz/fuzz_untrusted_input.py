"""Fuzz the places where untrusted input meets parsing code.

1. ``odata.compile_filter``: filters are written by the model. Invariant: it returns a predicate or
   raises ``FilterError``, and the predicate answers true or false for any row.
2. ``decode.decode_component``: the YAML in ``botcomponent.data`` is written by agent makers.
   Invariant: it never raises and always says whether it decoded.
3. ``Settings.from_env``: the environment address decides where the token goes. Invariant: an accepted
   address is https on a Dataverse host; anything else is refused with ``RuntimeError``.

Run on Linux with Python 3.12+ (atheris ships Linux wheels only):

    uv run --python 3.12 --group fuzz python fuzz/fuzz_untrusted_input.py -max_total_time=60
"""

import sys
import urllib.parse

import atheris

with atheris.instrument_imports(include=["microsoft_copilot_studio_metadata_mcp"]):
    from microsoft_copilot_studio_metadata_mcp import decode, odata
    from microsoft_copilot_studio_metadata_mcp.config import _DATAVERSE_SUFFIXES, Settings

_ROW = {"name": "Alpha", "n": 1, "when": "2026-01-01T00:00:00Z", "pub": None, "flag": True}
_FILTER_ATOMS = [
    "name", "n", "pub", "flag", " eq ", " ne ", " gt ", " and ", " or ", "not ", "(", ")", "'x'", "''", "1",
    "null", "true", "contains(", "startswith(", "endswith(", ",", "'", "-", "2026-01-01T00:00:00Z",
]  # fmt: skip
_YAML_ATOMS = [
    "kind: AdaptiveDialog\n", "kind: TaskDialog\n", "kind: GptComponentMetadata\n", "kind: KnowledgeSourceConfiguration\n",
    "beginDialog:\n", "  actions:\n", "    - kind: SendActivity\n", "action:\n", "  kind: InvokeFlowTaskAction\n",
    "  connectionProperties:\n", "    mode: Maker\n", "source:\n", "instructions: ", "  - ", ": ", "[", "{", "&a ", "*a\n",
    "2000-13-40\n", "!!", "|\n",
]  # fmt: skip


def _text(fdp: atheris.FuzzedDataProvider, atoms: list[str], free: int) -> str:
    text = "".join(fdp.PickValueInList(atoms) for _ in range(fdp.ConsumeIntInRange(0, 24)))
    return text + fdp.ConsumeUnicodeNoSurrogates(free)


def test_one_input(data: bytes) -> None:
    fdp = atheris.FuzzedDataProvider(data)

    try:
        predicate, _ = odata.compile_filter(_text(fdp, _FILTER_ATOMS, 48))
    except odata.FilterError:
        pass  # refusing is fine; any other exception is a bug
    else:
        assert isinstance(predicate(_ROW), bool)

    row = {"data": _text(fdp, _YAML_ATOMS, 256), "componenttype": fdp.ConsumeIntInRange(-1, 30)}
    assert isinstance(decode.decode_component(row)["decoded"], bool)  # must never raise

    try:
        settings = Settings.from_env({"DATAVERSE_URL": fdp.ConsumeUnicodeNoSurrogates(120)})
    except RuntimeError:
        return
    parts = urllib.parse.urlsplit(settings.url)
    assert parts.scheme == "https" and (parts.hostname or "").endswith(_DATAVERSE_SUFFIXES), settings.url


if __name__ == "__main__":
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()
