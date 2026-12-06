# Contributing to mcp-server-docs-search

Thanks for helping. Better ranking, more doc formats, new tools, and docs fixes are all welcome. The [good first issues](https://github.com/metraflaxtech-png/mcp-server-docs-search/labels/good%20first%20issue) are a concrete starting point.

## Quick start

```bash
git clone https://github.com/metraflaxtech-png/mcp-server-docs-search.git
cd mcp-server-docs-search
python3 -m pip install -e ".[dev]"
python3 -m pytest
mcp-server-docs-search search "rotate api keys" --root examples/docs
```

Python 3.10+ is required. There are **no runtime dependencies**; please keep it that way (optional extras are fine).

## Project layout

```
src/docs_search/index.py    # tokenizer, section splitter, BM25 index, read by heading (pure logic)
src/docs_search/server.py   # MCP JSON-RPC over stdio: initialize, tools/list, tools/call
src/docs_search/cli.py      # `serve` and `search` commands
examples/docs/              # small doc set used by tests and the CI smoke test
tests/
```

## Ground rules

- Every client-supplied path goes through `resolve_inside`.
- Expected failures return an `isError` tool result; never crash the server, never print to stdout outside the protocol (log to stderr).
- Ranking changes need a test in `tests/test_index.py` showing the query that improves, and the existing ranking tests must still pass.
- Update the tool table in `README.md` and the tool count in the CI smoke test when you add a tool.

Please follow the [Code of Conduct](CODE_OF_CONDUCT.md).
