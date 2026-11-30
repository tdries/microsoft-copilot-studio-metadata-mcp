"""Environment driven configuration.

Two modes:
- live: ``DATAVERSE_URL`` plus one way to get a token (Azure CLI, client secret or a ready token).
- snapshot: ``AGENT_SNAPSHOT_FILE`` points at a JSON export; no network, no credentials.
"""

from __future__ import annotations

import os
import re
import urllib.parse
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

# Tokens are only ever sent to these host suffixes. Sovereign clouds included.
_DATAVERSE_SUFFIXES = (
    ".dynamics.com",
    ".dynamics.cn",
    ".microsoftdynamics.us",
    ".microsoftdynamics.de",
    ".appsplatform.us",
    ".dynamics.eaglex.ic.gov",
    ".dynamics.microsoft.scloud",
)
_TRUE = ("1", "true", "yes", "on")
# scheme://host[:port] and nothing else: no user info, no backslash, no blank. The token goes to this host.
_ORIGIN = re.compile(r"^[a-z][a-z0-9+.-]*://[A-Za-z0-9.-]+(:[0-9]{1,5})?$")


def normalize_url(url: str) -> str:
    """Return ``https://host`` with no path, query or trailing slash."""
    url = (url or "").strip()
    if not url:
        return ""
    if "://" not in url:
        url = "https://" + url
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:  # for example a half written IPv6 address
        return url
    return f"{parts.scheme.lower()}://{parts.netloc}".rstrip("/")


@dataclass
class Settings:
    url: str = ""  # https://<org>.crm4.dynamics.com
    auth: str = "azcli"  # azcli | client_secret | token
    tenant_id: str | None = None
    client_id: str | None = None
    client_secret: str | None = None
    access_token: str | None = None
    snapshot_file: Path | None = None  # set = snapshot mode
    snapshot_dir: Path = Path.home() / ".microsoft-copilot-studio-metadata" / "snapshots"
    include_transcripts: bool = False
    timeout: float = 60.0
    cache_seconds: float = 300.0

    @property
    def mode(self) -> str:
        return "snapshot" if self.snapshot_file else "live"

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        src: Mapping[str, str] = env if env is not None else os.environ

        def val(key: str) -> str:
            return src.get(key, "").strip()

        snapshot = val("AGENT_SNAPSHOT_FILE")
        url = normalize_url(val("DATAVERSE_URL"))
        if not snapshot and not url:
            raise RuntimeError(
                "Set DATAVERSE_URL (e.g. https://yourorg.crm4.dynamics.com; find it in Power Apps under "
                "Settings > Session details > Instance url), or AGENT_SNAPSHOT_FILE to work from an export."
            )
        if url:
            if not _ORIGIN.match(url):
                raise RuntimeError("DATAVERSE_URL must be a plain address: https://host, with no user name, path or spaces.")
            parts = urllib.parse.urlsplit(url)
            host = parts.hostname or ""
            if parts.scheme != "https":
                raise RuntimeError("DATAVERSE_URL must use https.")
            if not host.endswith(_DATAVERSE_SUFFIXES) and val("DATAVERSE_ALLOW_ANY_HOST").lower() not in _TRUE:
                raise RuntimeError(
                    f"DATAVERSE_URL host '{host}' is not a Dataverse host (*.dynamics.com and sovereign "
                    "variants). Refusing to send a token there. Set DATAVERSE_ALLOW_ANY_HOST=1 to override."
                )
        token = val("DATAVERSE_ACCESS_TOKEN") or None
        secret = val("AZURE_CLIENT_SECRET") or None
        auth = val("DATAVERSE_AUTH").lower() or ("token" if token else "client_secret" if secret else "azcli")
        if auth not in ("azcli", "client_secret", "token"):
            raise RuntimeError("DATAVERSE_AUTH must be azcli, client_secret or token.")
        if auth == "client_secret" and not snapshot:
            missing = [k for k in ("AZURE_TENANT_ID", "AZURE_CLIENT_ID", "AZURE_CLIENT_SECRET") if not val(k)]
            if missing:
                raise RuntimeError("client_secret auth needs " + ", ".join(missing) + ".")
        if auth == "token" and not token and not snapshot:
            raise RuntimeError("token auth needs DATAVERSE_ACCESS_TOKEN.")

        def number(key: str, default: float) -> float:
            try:
                return max(1.0, float(val(key))) if val(key) else default
            except ValueError:
                return default

        settings = cls(
            url=url,
            auth=auth,
            tenant_id=val("AZURE_TENANT_ID") or None,
            client_id=val("AZURE_CLIENT_ID") or None,
            client_secret=secret,
            access_token=token,
            snapshot_file=Path(snapshot).expanduser() if snapshot else None,
            include_transcripts=val("AGENT_INCLUDE_TRANSCRIPTS").lower() in _TRUE,
            timeout=number("DATAVERSE_TIMEOUT", 60.0),
            cache_seconds=number("AGENT_CACHE_SECONDS", 300.0),
        )
        if val("AGENT_SNAPSHOT_DIR"):
            settings.snapshot_dir = Path(val("AGENT_SNAPSHOT_DIR")).expanduser()
        return settings
