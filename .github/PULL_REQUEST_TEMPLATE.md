<!-- Thanks for contributing. Keep pull requests focused and small where possible. -->

## What and why

<!-- What does this change, and why? Link any related issue: Closes #123 -->

## Checklist

- [ ] `uv run pytest` passes, and I added or updated tests for the change
- [ ] `uv run ruff check .` and `uv run ruff format --check .` are clean
- [ ] `uv run mypy` is clean (strict)
- [ ] No new **runtime** dependency (this project is the standard library plus `mcp` and `pyyaml`)
- [ ] The server stays **read only**: GET requests only, no new table outside `model.TABLES`
- [ ] Nothing from a real environment is included: no export, no agent names, no addresses, no ids
- [ ] README and CHANGELOG are updated if behaviour or the tool schema changed
- [ ] If a tool name or argument changed, I updated `tests/tool_contract.json` **on purpose** and noted it in the CHANGELOG (the tool schema is the public API)
