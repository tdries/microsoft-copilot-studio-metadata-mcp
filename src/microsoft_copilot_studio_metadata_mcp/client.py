"""Two read only data sources behind one interface.

``DataverseSource`` calls the Dataverse Web API (OData v4) with stdlib urllib. It only ever
issues GET requests. ``SnapshotSource`` answers the same calls from a JSON export, with no
network. Both return rows in one shape: plain column names, plus ``<column>_label`` for the
formatted value Dataverse provides (owner names, option labels).
"""

from __future__ import annotations

import contextlib
import json
import logging
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Protocol

from . import odata
from .config import Settings
from .model import TABLES

log = logging.getLogger(__name__)
Row = dict[str, Any]

_API = "/api/data/v9.2/"
_FORMATTED = "@OData.Community.Display.V1.FormattedValue"
_PAGE_SIZE = 1000
_MAX_BODY = 64 * 1024 * 1024


class SourceError(Exception):
    """A read failed. ``hint`` tells the model what to do next."""

    def __init__(self, message: str, *, status: int | None = None, hint: str = "") -> None:
        super().__init__(message)
        self.status = status
        self.hint = hint


class Source(Protocol):
    mode: str

    def describe(self) -> dict[str, Any]: ...
    def fetch(
        self,
        table: str,
        *,
        select: list[str] | None = None,
        filter: str | None = None,
        orderby: str | None = None,
        top: int | None = None,
    ) -> list[Row]: ...
    def fetch_links(self, table: str) -> list[Row]: ...
    def tables(self) -> dict[str, dict[str, Any]]: ...
    def columns(self, table: str) -> list[dict[str, Any]]: ...
    def options(self, table: str, column: str) -> dict[int, str]: ...


def clean_row(raw: Row) -> Row:
    """Turn OData annotations into ``_label`` columns and drop the rest."""
    out: Row = {}
    for key, value in raw.items():
        if key.endswith(_FORMATTED):
            out[key[: -len(_FORMATTED)] + "_label"] = value
        elif "@" not in key:
            out[key] = value
    return out


# ---------------------------------------------------------------- tokens


class TokenProvider:
    """Gets and caches a bearer token for one Dataverse environment."""

    def __init__(self, settings: Settings) -> None:
        self.s = settings
        self._token: str | None = settings.access_token if settings.auth == "token" else None
        self._expires = float("inf") if self._token else 0.0

    def token(self) -> str:
        if self._token and time.time() < self._expires - 120:
            return self._token
        if self.s.auth == "token":
            raise SourceError(
                "DATAVERSE_ACCESS_TOKEN is missing or expired.",
                status=401,
                hint="Supply a fresh token, or switch DATAVERSE_AUTH to azcli or client_secret.",
            )
        if self.s.auth == "client_secret":
            self._token, self._expires = self._client_secret()
        else:
            self._token, self._expires = self._azure_cli()
        return self._token

    def invalidate(self) -> None:
        if self.s.auth != "token":
            self._token, self._expires = None, 0.0

    def _azure_cli(self) -> tuple[str, float]:
        cmd = ["az", "account", "get-access-token", "--resource", self.s.url, "--output", "json"]
        if self.s.tenant_id:
            cmd += ["--tenant", self.s.tenant_id]
        try:
            done = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)  # noqa: S603
        except FileNotFoundError as exc:
            raise SourceError(
                "The Azure CLI ('az') is not installed.",
                hint=(
                    "Install it and run 'az login', or set DATAVERSE_AUTH=client_secret with AZURE_TENANT_ID, "
                    "AZURE_CLIENT_ID and AZURE_CLIENT_SECRET."
                ),
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise SourceError("The Azure CLI did not answer within 60 seconds.", hint="Run 'az login' in a terminal.") from exc
        if done.returncode != 0:
            raise SourceError(
                "The Azure CLI could not get a token for this environment.",
                status=401,
                hint="Run 'az login' (add --tenant <id> for a guest tenant) and try again.",
            )
        data = json.loads(done.stdout)
        return str(data["accessToken"]), float(data.get("expires_on") or time.time() + 3000)

    def _client_secret(self) -> tuple[str, float]:
        tenant = urllib.parse.quote(self.s.tenant_id or "", safe="")
        body = urllib.parse.urlencode(
            {
                "grant_type": "client_credentials",
                "client_id": self.s.client_id or "",
                "client_secret": self.s.client_secret or "",
                "scope": f"{self.s.url}/.default",
            }
        ).encode()
        req = urllib.request.Request(  # noqa: S310 - fixed https host
            f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token", data=body, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=self.s.timeout) as resp:  # noqa: S310
                data = json.loads(resp.read(1_000_000))
        except urllib.error.HTTPError as exc:
            raise SourceError(
                "Entra ID refused the client credentials.",
                status=exc.code,
                hint=(
                    "Check AZURE_TENANT_ID, AZURE_CLIENT_ID and AZURE_CLIENT_SECRET, and that the app is added "
                    "to the environment as an application user with a read role."
                ),
            ) from exc
        except urllib.error.URLError as exc:
            raise SourceError(f"Cannot reach Entra ID: {exc.reason}") from exc
        return str(data["access_token"]), time.time() + float(data.get("expires_in", 3000))


# ---------------------------------------------------------------- live


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect would carry the bearer token to another host, so none is followed."""

    def redirect_request(self, req: urllib.request.Request, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> None:
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


class DataverseSource:
    mode = "live"

    def __init__(self, settings: Settings, tokens: TokenProvider | None = None) -> None:
        self.s = settings
        self.base = settings.url + _API
        self.tokens = tokens or TokenProvider(settings)
        self._entity_sets: dict[str, str] = {}
        self._tables: dict[str, dict[str, Any]] | None = None

    # -- http
    def _get(self, url: str, *, retry: bool = True) -> Any:
        if not url.startswith(self.base):
            raise SourceError("Refusing to follow a link outside this environment.")
        req = urllib.request.Request(
            url,
            method="GET",
            headers={  # noqa: S310 - base is validated https
                "Authorization": "Bearer " + self.tokens.token(),
                "Accept": "application/json",
                "OData-MaxVersion": "4.0",
                "OData-Version": "4.0",
                "Prefer": f'odata.include-annotations="OData.Community.Display.V1.FormattedValue",odata.maxpagesize={_PAGE_SIZE}',
            },
        )
        log.debug("GET %s", url.split("?", 1)[0])
        try:
            with _OPENER.open(req, timeout=self.s.timeout) as resp:
                return json.loads(resp.read(_MAX_BODY))
        except urllib.error.HTTPError as exc:
            if exc.code == 401 and retry:
                self.tokens.invalidate()
                return self._get(url, retry=False)
            if exc.code == 429 and retry:
                time.sleep(min(float(exc.headers.get("Retry-After") or 2), 20))
                return self._get(url, retry=False)
            detail = ""
            with contextlib.suppress(Exception):  # best effort detail only
                detail = str(json.loads(exc.read(100_000)).get("error", {}).get("message", ""))[:300]
            hints = {
                401: "The token was rejected. Sign in again (az login) or check the app registration.",
                403: "Your security role cannot read this table. A maker sees own agents only; transcripts "
                "and content packs usually need an admin or a dedicated read role.",
                404: "This table or column does not exist in this environment. Run verify_model.",
                400: "Dataverse rejected the query. Check column names with describe_table.",
            }
            raise SourceError(
                f"Dataverse answered {exc.code}. {detail}".strip(), status=exc.code, hint=hints.get(exc.code, "")
            ) from exc
        except urllib.error.URLError as exc:
            raise SourceError(f"Cannot reach {self.s.url}: {exc.reason}", hint="Check DATAVERSE_URL and your network.") from exc

    # -- metadata
    def entity_set(self, table: str) -> str:
        known = TABLES.get(table, {}).get("entity_set")
        if known:
            return str(known)
        if table not in self._entity_sets:
            meta = self._get(f"{self.base}EntityDefinitions(LogicalName='{table}')?$select=EntitySetName")
            self._entity_sets[table] = str(meta["EntitySetName"])
        return self._entity_sets[table]

    def tables(self) -> dict[str, dict[str, Any]]:
        if self._tables is None:
            data = self._get(f"{self.base}EntityDefinitions?$select=LogicalName,EntitySetName,IsIntersect")
            self._tables = {
                e["LogicalName"]: {"entity_set": e.get("EntitySetName"), "is_intersect": bool(e.get("IsIntersect"))}
                for e in data.get("value", [])
            }
            for name, info in self._tables.items():
                if info["entity_set"]:
                    self._entity_sets.setdefault(name, info["entity_set"])
        return self._tables

    def columns(self, table: str) -> list[dict[str, Any]]:
        data = self._get(
            f"{self.base}EntityDefinitions(LogicalName='{table}')/Attributes?$select=LogicalName,AttributeType,IsValidForRead"
        )
        return sorted(
            (
                {"name": a["LogicalName"], "type": a.get("AttributeType")}
                for a in data.get("value", [])
                if a.get("IsValidForRead", True)
            ),
            key=lambda c: c["name"],
        )

    def options(self, table: str, column: str) -> dict[int, str]:
        data = self._get(
            f"{self.base}EntityDefinitions(LogicalName='{table}')/Attributes(LogicalName='{column}')"
            "/Microsoft.Dynamics.CRM.PicklistAttributeMetadata?$select=LogicalName&$expand=OptionSet($select=Options)"
        )
        out: dict[int, str] = {}
        for opt in (data.get("OptionSet") or {}).get("Options", []):
            text = ((opt.get("Label") or {}).get("UserLocalizedLabel") or {}).get("Label")
            out[int(opt["Value"])] = str(text or "")
        return out

    def describe(self) -> dict[str, Any]:
        who = self._get(self.base + "WhoAmI")
        return {
            "mode": "live",
            "environment": self.s.url,
            "auth": self.s.auth,
            "user_id": who.get("UserId"),
            "organization_id": who.get("OrganizationId"),
        }

    # -- data
    def fetch(
        self,
        table: str,
        *,
        select: list[str] | None = None,
        filter: str | None = None,
        orderby: str | None = None,
        top: int | None = None,
    ) -> list[Row]:
        params: dict[str, str] = {}
        if select:
            params["$select"] = ",".join(select)
        if filter:
            params["$filter"] = filter
        if orderby:
            params["$orderby"] = orderby
        if top:
            params["$top"] = str(top)
        url = self.base + self.entity_set(table)
        if params:
            url += "?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
        rows: list[Row] = []
        while url:
            page = self._get(url)
            rows.extend(clean_row(r) for r in page.get("value", []))
            url = page.get("@odata.nextLink") or ""
            if top and len(rows) >= top:
                return rows[:top]
        return rows

    def fetch_links(self, table: str) -> list[Row]:
        """Rows of a many to many link table as {left key: id, right key: id}.

        Reads the intersect entity set itself. That returns every link, also to a flow or connection
        this identity cannot read, which an $expand silently leaves out. Falls back to $expand on the
        left table when the intersect set is not exposed.
        """
        left, right = TABLES[table]["links"]
        left_key, right_key = TABLES[left]["key"], TABLES[right]["key"]
        if left == right:  # self relation: the intersect entity names its columns ...idone / ...idtwo
            left_key, right_key = left_key + "one", right_key + "two"
        try:
            rows = self.fetch(table, select=[left_key, right_key])
        except SourceError as exc:
            if exc.status not in (400, 404, 501) or left == right:
                raise
            rows = self._links_by_expand(table, left, left_key, right_key)
        seen: set[tuple[Any, Any]] = set()
        out: list[Row] = []
        for row in rows:
            pair = (row.get(left_key), row.get(right_key))
            if all(pair) and pair not in seen:
                seen.add(pair)
                out.append({left_key: pair[0], right_key: pair[1]})
        return out

    def _links_by_expand(self, table: str, left: str, left_key: str, right_key: str) -> list[Row]:
        url = f"{self.base}{self.entity_set(left)}?$select={left_key}&$expand={table}($select={right_key})"
        rows: list[Row] = []
        while url:
            page = self._get(url)
            for parent in page.get("value", []):
                for child in parent.get(table) or []:
                    rows.append({left_key: parent.get(left_key), right_key: child.get(right_key)})
            url = page.get("@odata.nextLink") or ""
        return rows


# ---------------------------------------------------------------- snapshot


class SnapshotSource:
    """Answers from a JSON export: {"exportedAt", "instance", "tables": {name: [rows]}}."""

    mode = "snapshot"

    def __init__(self, path: Path) -> None:
        self.path = path
        try:
            with open(path, encoding="utf-8") as fh:
                doc = json.load(fh)
        except FileNotFoundError as exc:
            raise SourceError(f"Snapshot file not found: {path}", hint="Check AGENT_SNAPSHOT_FILE.") from exc
        except ValueError as exc:
            raise SourceError(f"Snapshot file is not valid JSON: {path}") from exc
        if not isinstance(doc, dict) or not isinstance(doc.get("tables"), dict):
            raise SourceError(
                "Snapshot must be a JSON object with a 'tables' object.", hint="Create one with save_snapshot in live mode."
            )
        self.exported_at = doc.get("exportedAt")
        self.instance = doc.get("instance")
        self._data: dict[str, list[Row]] = {}
        for name, rows in doc["tables"].items():
            if isinstance(rows, dict):  # tolerate {"rows": [...]} or an OData {"value": [...]}
                rows = rows.get("rows") or rows.get("value") or []
            self._data[name] = [clean_row(r) for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []

    def describe(self) -> dict[str, Any]:
        return {"mode": "snapshot", "file": str(self.path), "environment": self.instance, "exported_at": self.exported_at}

    def tables(self) -> dict[str, dict[str, Any]]:
        return {
            n: {"entity_set": None, "is_intersect": TABLES.get(n, {}).get("ring") == "link", "rows": len(r)}
            for n, r in self._data.items()
        }

    def columns(self, table: str) -> list[dict[str, Any]]:
        if table not in self._data:
            raise SourceError(
                f"Table '{table}' is not in this snapshot.",
                status=404,
                hint="Tables in the snapshot: " + ", ".join(sorted(self._data)),
            )
        seen: dict[str, str] = {}
        for row in self._data[table][:500]:
            for key, value in row.items():
                if key.endswith("_label"):
                    continue
                if value is not None:
                    seen[key] = type(value).__name__
                else:
                    seen.setdefault(key, "unknown")
        return [{"name": k, "type": v} for k, v in sorted(seen.items())]

    def fetch_links(self, table: str) -> list[Row]:
        return self.fetch(table)

    def options(self, table: str, column: str) -> dict[int, str]:
        out: dict[int, str] = {}
        for row in self._data.get(table, []):
            value = row.get(column)
            if isinstance(value, int) and not isinstance(value, bool) and row.get(column + "_label"):
                out[value] = str(row[column + "_label"])
        return out

    def fetch(
        self,
        table: str,
        *,
        select: list[str] | None = None,
        filter: str | None = None,
        orderby: str | None = None,
        top: int | None = None,
    ) -> list[Row]:
        if table not in self._data:
            raise SourceError(
                f"Table '{table}' is not in this snapshot.",
                status=404,
                hint="Tables in the snapshot: " + ", ".join(sorted(self._data)),
            )
        where, _ = odata.compile_filter(filter)
        return odata.apply(self._data[table], select=select or [], where=where, orderby=odata.check_orderby(orderby), top=top)


def make_source(settings: Settings) -> Source:
    if settings.snapshot_file:
        return SnapshotSource(settings.snapshot_file)
    return DataverseSource(settings)
