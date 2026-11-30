import pytest

from microsoft_copilot_studio_metadata_mcp.client import SnapshotSource, SourceError, TokenProvider
from microsoft_copilot_studio_metadata_mcp.config import Settings, normalize_url


def test_normalize_url() -> None:
    assert normalize_url("contoso.crm4.dynamics.com/main.aspx?x=1") == "https://contoso.crm4.dynamics.com"
    assert normalize_url(" https://contoso.crm.dynamics.com/ ") == "https://contoso.crm.dynamics.com"


def test_modes_and_auth_selection() -> None:
    s = Settings.from_env({"DATAVERSE_URL": "https://contoso.crm4.dynamics.com"})
    assert (s.mode, s.auth, s.include_transcripts) == ("live", "azcli", False)
    s = Settings.from_env({"DATAVERSE_URL": "contoso.crm4.dynamics.com", "DATAVERSE_ACCESS_TOKEN": "x"})
    assert s.auth == "token"
    s = Settings.from_env(
        {
            "DATAVERSE_URL": "https://c.crm.dynamics.com",
            "AZURE_TENANT_ID": "t",
            "AZURE_CLIENT_ID": "c",
            "AZURE_CLIENT_SECRET": "s",
        }
    )
    assert s.auth == "client_secret"
    s = Settings.from_env({"AGENT_SNAPSHOT_FILE": "~/x.json", "AGENT_INCLUDE_TRANSCRIPTS": "yes", "AGENT_CACHE_SECONDS": "junk"})
    assert s.mode == "snapshot" and s.include_transcripts and s.cache_seconds == 300.0


@pytest.mark.parametrize(
    "env",
    [
        {},
        {"DATAVERSE_URL": "http://contoso.crm4.dynamics.com"},
        {"DATAVERSE_URL": "https://dynamics.com.evil.example"},
        {"DATAVERSE_URL": "https://evil.example/contoso.crm4.dynamics.com"},
        {"DATAVERSE_URL": "https://c.crm.dynamics.com", "DATAVERSE_AUTH": "magic"},
        {"DATAVERSE_URL": "https://c.crm.dynamics.com", "DATAVERSE_AUTH": "client_secret"},
        {"DATAVERSE_URL": "https://c.crm.dynamics.com", "DATAVERSE_AUTH": "token"},
    ],
)
def test_refuses_unsafe_or_incomplete_settings(env: dict[str, str]) -> None:
    with pytest.raises(RuntimeError):
        Settings.from_env(env)


def test_token_provider_static_and_missing_cli(monkeypatch: pytest.MonkeyPatch) -> None:
    assert TokenProvider(Settings(url="https://c.crm.dynamics.com", auth="token", access_token="abc")).token() == "abc"
    monkeypatch.setenv("PATH", "/nonexistent")
    with pytest.raises(SourceError) as err:
        TokenProvider(Settings(url="https://c.crm.dynamics.com", auth="azcli")).token()
    assert "az login" in err.value.hint


def test_snapshot_source_rejects_bad_files(tmp_path) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(SourceError):
        SnapshotSource(tmp_path / "missing.json")
    (tmp_path / "bad.json").write_text("{not json")
    with pytest.raises(SourceError):
        SnapshotSource(tmp_path / "bad.json")
    (tmp_path / "shape.json").write_text("[1,2]")
    with pytest.raises(SourceError):
        SnapshotSource(tmp_path / "shape.json")
    (tmp_path / "ok.json").write_text('{"tables": {"bot": {"value": [{"botid": "1", "x@odata.etag": "e"}]}}}')
    src = SnapshotSource(tmp_path / "ok.json")
    assert src.fetch("bot") == [{"botid": "1"}]
    with pytest.raises(SourceError):
        src.fetch("nope")
