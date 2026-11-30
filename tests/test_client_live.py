"""The live client against a local stand in for the Dataverse Web API (no network, no Microsoft)."""

from __future__ import annotations

import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import pytest

from microsoft_copilot_studio_metadata_mcp.client import DataverseSource, SourceError, TokenProvider
from microsoft_copilot_studio_metadata_mcp.config import Settings
from microsoft_copilot_studio_metadata_mcp.inventory import Inventory

from . import conftest as fx

FMT = "@OData.Community.Display.V1.FormattedValue"


class Fake(BaseHTTPRequestHandler):
    seen: list[tuple[str, str]] = []
    reject_first = False
    forbid: set[str] = set()
    no_expand = False
    no_set = False
    doc: dict[str, Any] = {}

    def log_message(self, *a: Any) -> None:  # quiet
        pass

    def _send(self, code: int, body: Any, headers: dict[str, str] | None = None) -> None:
        raw = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self) -> None:  # the client must never write
        Fake.seen.append(("POST", self.path))
        self._send(405, {})

    do_PATCH = do_DELETE = do_PUT = do_POST

    def do_GET(self) -> None:
        Fake.seen.append(("GET", self.path))
        if Fake.reject_first:
            Fake.reject_first = False
            return self._send(401, {"error": {"message": "expired"}})
        if self.headers.get("Authorization") not in ("Bearer t1", "Bearer t2"):
            return self._send(401, {"error": {"message": "no token"}})
        url = urllib.parse.urlsplit(self.path)
        q = urllib.parse.parse_qs(url.query)
        name = url.path.rsplit("/", 1)[-1]
        if name == "moved":
            self.send_response(302)
            self.send_header("Location", f"http://{self.headers['Host']}/stolen")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        tables = Fake.doc["tables"]
        if name == "WhoAmI":
            return self._send(200, {"UserId": "u1", "OrganizationId": "o1"})
        if name == "EntityDefinitions":
            return self._send(
                200,
                {
                    "value": [{"LogicalName": n, "EntitySetName": n + "set", "IsIntersect": "_" in n} for n in tables]
                    + [{"LogicalName": "botsurprise", "EntitySetName": "botsurprises", "IsIntersect": False}]
                },
            )
        if name.startswith("EntityDefinitions("):
            return self._send(200, {"EntitySetName": name.split("'")[1] + "set"})
        if name == "Attributes":
            return self._send(
                200,
                {
                    "value": [
                        {"LogicalName": "name", "AttributeType": "String"},
                        {"LogicalName": "hidden", "AttributeType": "String", "IsValidForRead": False},
                    ]
                },
            )
        if name.endswith("PicklistAttributeMetadata"):
            return self._send(
                200,
                {
                    "OptionSet": {
                        "Options": [
                            {"Value": 9, "Label": {"UserLocalizedLabel": {"Label": "Onderwerp (V2)"}}},
                            {"Value": 77, "Label": {"UserLocalizedLabel": {"Label": "Brand new kind"}}},
                        ]
                    }
                },
            )
        sets = {
            "bots": "bot",
            "botcomponents": "botcomponent",
            "workflows": "workflow",
            "connectionreferences": "connectionreference",
        }
        table = sets.get(name) or (name[:-3] if name.endswith("set") else name)
        if name.endswith("set") and Fake.no_set:
            return self._send(404, {"error": {"message": "Resource not found for the segment"}})
        if table in Fake.forbid:
            return self._send(403, {"error": {"message": "Principal user is missing prvRead privilege"}})
        if "$expand" in q:
            if Fake.no_expand:
                return self._send(400, {"error": {"message": "bad expand"}})
            link = q["$expand"][0].split("(")[0]
            right = [k for k in (tables.get(link) or [{}])[0] if k != "botcomponentid"] or ["x"]
            out = []
            for c in tables["botcomponent"]:
                kids = [{right[0]: r[right[0]]} for r in tables.get(link, []) if r["botcomponentid"] == c["botcomponentid"]]
                out.append({"botcomponentid": c["botcomponentid"], link: kids})
            return self._send(200, {"value": out})
        if table not in tables:
            return self._send(404, {"error": {"message": "Resource not found for the segment"}})
        rows = [dict(r) for r in tables[table]]
        if table == "bot":
            for r in rows:
                r["_ownerid_value" + FMT] = r.pop("_ownerid_value_label")
                r["@odata.etag"] = 'W/"1"'
        skip = int(q.get("$skiptoken", ["0"])[0])
        page = rows[skip : skip + 5]
        body: dict[str, Any] = {"value": page}
        if skip + 5 < len(rows):
            host = self.headers["Host"]
            body["@odata.nextLink"] = f"http://{host}{url.path}?$skiptoken={skip + 5}"
        self._send(200, body)


@pytest.fixture()
def live(fixture_doc: dict[str, Any]) -> Any:
    Fake.seen, Fake.reject_first, Fake.forbid, Fake.no_expand, Fake.no_set, Fake.doc = [], False, set(), False, False, fixture_doc
    httpd = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    settings = Settings(url=f"http://127.0.0.1:{httpd.server_port}", auth="token", access_token="t1", timeout=5)
    yield DataverseSource(settings)
    httpd.shutdown()


def test_pages_labels_and_annotations(live: DataverseSource) -> None:
    comps = live.fetch("botcomponent", select=["botcomponentid", "name"])
    assert len(comps) == 15  # three pages of five followed through @odata.nextLink
    bots = live.fetch("bot")
    assert bots[0]["_ownerid_value_label"] == "Ada Maker" and not any("@" in k for k in bots[0])
    assert len(live.fetch("botcomponent", top=3)) == 3


def test_query_options_are_encoded(live: DataverseSource) -> None:
    live.fetch("bot", select=["name"], filter="contains(name,'a&b') and publishedon eq null", orderby="name desc", top=2)
    path = Fake.seen[-1][1]
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)
    assert q == {
        "$select": ["name"],
        "$filter": ["contains(name,'a&b') and publishedon eq null"],
        "$orderby": ["name desc"],
        "$top": ["2"],
    }


def test_whole_inventory_loads_over_http_with_get_only(live: DataverseSource) -> None:
    inv = Inventory.load(live)
    assert len(inv.agents) == 3 and len(inv.components) == 15 and len(inv.unattached) == 1
    helpdesk = inv.agents[fx.A1]
    assert "Look up order" in {u["value"] for u in helpdesk.uses if u["kind"] == "flow"}
    assert "Office 365 Outlook" in {u["value"] for u in helpdesk.uses if u["kind"] == "connection_reference"}
    assert {m for m, _ in Fake.seen} == {"GET"}
    workflow_call = next(p for _, p in Fake.seen if "/workflows" in p)
    assert "category%20eq%205" in workflow_call and "clientdata" not in workflow_call  # names only, cloud flows only
    assert any("not readable" in w for w in inv.warnings)  # tables the fake does not have are reported, not fatal


def test_links_read_the_intersect_set_and_fall_back_to_expand(live: DataverseSource) -> None:
    expected = [
        {"botcomponentid": "00000000-0000-0000-0000-000000000002", "workflowid": fx.FLOW},
        {"botcomponentid": "00000000-0000-0000-0000-000000000004", "workflowid": fx.GONE_FLOW},
    ]  # duplicate dropped
    assert live.fetch_links("botcomponent_workflow") == expected
    assert "botcomponent_workflowset?%24select=botcomponentid%2Cworkflowid" in Fake.seen[-1][1]
    Fake.no_set = True
    assert live.fetch_links("botcomponent_workflow") == expected
    assert "$expand=botcomponent_workflow" in urllib.parse.unquote(Fake.seen[-1][1])


def test_expired_token_is_refreshed_once(live: DataverseSource) -> None:
    class Rotating(TokenProvider):
        calls = 0

        def token(self) -> str:
            return "t2" if self.calls else "t1"

        def invalidate(self) -> None:
            Rotating.calls += 1

    live.tokens = Rotating(live.s)
    Fake.reject_first = True
    assert live.describe()["user_id"] == "u1" and Rotating.calls == 1


def test_errors_carry_a_next_step(live: DataverseSource) -> None:
    Fake.forbid = {"bot"}
    with pytest.raises(SourceError) as err:
        live.fetch("bot")
    assert err.value.status == 403 and "prvRead" in str(err.value) and "role" in err.value.hint
    with pytest.raises(SourceError) as err:
        live.fetch("botcontentpack")
    assert err.value.status == 404 and "verify_model" in err.value.hint
    live.tokens = TokenProvider(Settings(url=live.s.url, auth="token", access_token="wrong"))
    with pytest.raises(SourceError) as err:
        live.fetch("bot")
    assert err.value.status == 401


def test_never_follows_a_link_out_of_the_environment(live: DataverseSource) -> None:
    with pytest.raises(SourceError, match="outside this environment"):
        live._get("https://evil.example.com/api/data/v9.2/bots")


def test_never_follows_a_redirect(live: DataverseSource) -> None:
    with pytest.raises(SourceError) as err:
        live._get(live.base + "/moved")
    assert err.value.status == 302 and ("GET", "/stolen") not in Fake.seen


def test_metadata_calls(live: DataverseSource) -> None:
    assert live.tables()["botsurprise"] == {"entity_set": "botsurprises", "is_intersect": False}
    assert live.columns("bot") == [{"name": "name", "type": "String"}]
    assert live.options("botcomponent", "componenttype") == {9: "Onderwerp (V2)", 77: "Brand new kind"}


def test_verify_model_reports_drift(live: DataverseSource, monkeypatch: pytest.MonkeyPatch) -> None:
    from microsoft_copilot_studio_metadata_mcp import server

    server.reset()
    monkeypatch.setattr(server, "_source", live)
    monkeypatch.setattr(server, "_settings", live.s)
    report = json.loads(server.verify_model())
    server.reset()
    assert report["matches_model"] is False and report["tables_here_unknown_to_model"] == ["botsurprise"]
    assert report["option_sets"]["botcomponent.componenttype"]["unknown_to_model"] == {"77": "Brand new kind"}
    assert report["option_sets"]["botcomponent.componenttype"]["local_labels"]["9"] == "Onderwerp (V2)"
