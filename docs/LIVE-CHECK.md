# The read only live check of 27 November 2026

## What was done

The Python client could not sign in from the build environment, so the check ran in two halves:

1. `scripts/list_requests.py` printed every GET the server issues (inventory load, default `query` selects
   per table, column metadata, option sets).
2. Those requests were sent from a signed in browser tab on the environment's own address, with the same
   headers the client uses. Only status codes, row counts and column names were read back.

## Results

| Request group | Result |
|---|---|
| `WhoAmI`, `EntityDefinitions` | 200. 1070 tables in the environment |
| `bots` with the inventory select | 200, 21 rows, formatted value annotations present |
| `botcomponents` with the inventory select | 200, 334 rows in one page |
| Link tables through `$expand` | 200, but incomplete: 2 flow links |
| Link tables through the intersect entity sets (`<name>set`) | 200 for all eleven: 3 flow links |
| Referenced tables with name columns only | 200. Every column in the model exists |
| Default `query` select per table, including `filedata_name` | 200 |
| Column metadata per table | 200 |
| Option sets through `PicklistAttributeMetadata` | 200. Values 0 to 20 for component type, all as in the model |
| `botcontentpacks` | 403 for a maker role |

Facts worth keeping:

* Intersect entity set names follow `<logical name>set`, and the sets accept `$select` on the two id columns.
* The self relation `botcomponent_botcomponent` uses `botcomponentidone` and `botcomponentidtwo`.
* Intersect sets return links of all agents, also those the caller cannot see. The inventory only uses
  links whose component is visible.
* 12 components had no parent agent: classic types 0, 2, 4, 6, 7, 8.

## Still open

The Python client signing in by itself. Run:

```bash
az login
DATAVERSE_LIVE=1 DATAVERSE_URL=https://<org>.crm4.dynamics.com uv run pytest tests/test_live.py -s
```

If the Azure CLI route is refused by tenant policy, use an app registration (see `.env.example`) or repeat
the browser method above.
