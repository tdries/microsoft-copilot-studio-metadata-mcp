"""Print every GET request the server issues, without sending any.

    uv run python scripts/list_requests.py https://yourorg.crm4.dynamics.com

Use it to review what the server asks of an environment, or to replay the requests from a signed in
browser session when the Python client cannot sign in.
"""

from __future__ import annotations

import sys
import urllib.parse
from typing import Any

from microsoft_copilot_studio_metadata_mcp import model
from microsoft_copilot_studio_metadata_mcp.client import DataverseSource
from microsoft_copilot_studio_metadata_mcp.config import Settings
from microsoft_copilot_studio_metadata_mcp.inventory import Inventory

HEAVY = {"data", "configuration", "applicationmanifestinformation", "synchronizationstatus", "content"}


def main() -> None:
    org = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "https://yourorg.crm4.dynamics.com"
    urls: list[str] = []

    class Recorder(DataverseSource):
        def _get(self, url: str, *, retry: bool = True) -> Any:
            if url not in urls:
                urls.append(url)
            if "EntityDefinitions(" in url and url.endswith("$select=EntitySetName"):
                return {"EntitySetName": url.split("'")[1] + "set"}
            return {"value": []}

    src = Recorder(Settings(url=org, auth="token", access_token="not-used"))
    src.describe()
    src.tables()
    Inventory.load(src)
    for name, spec in model.TABLES.items():
        if spec["ring"] == "link" or spec.get("sensitive"):
            continue
        src.columns(name)
        src.fetch(name, select=[c for c in [spec.get("key"), *spec.get("columns", {})] if c and c not in HEAVY], top=3)
    for key in model.OPTION_SETS:
        table, column = key.split(".", 1)
        if column not in ("statecode", "statuscode"):
            src.options(table, column)
    for url in urls:
        print(urllib.parse.unquote(url))
    print(f"\n{len(urls)} GET requests, no other method.", file=sys.stderr)


if __name__ == "__main__":
    main()
