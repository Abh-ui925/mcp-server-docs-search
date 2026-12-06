import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

from docs_search.cli import main
from docs_search.index import DocsIndex
from docs_search.server import TOOLS, handle, serve

EXAMPLES = Path(__file__).resolve().parent.parent / "examples" / "docs"


@pytest.fixture()
def index():
    return DocsIndex(EXAMPLES)


def call(index, name, args, msg_id=1):
    return handle(index, {"jsonrpc": "2.0", "id": msg_id, "method": "tools/call", "params": {"name": name, "arguments": args}})


def test_initialize_and_tools_list(index):
    r = handle(index, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}})
    assert r["result"]["protocolVersion"] == "2025-03-26"
    names = {t["name"] for t in handle(index, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"]}
    assert names == {"search_docs", "read_doc", "list_docs"}
    assert all(t["description"] and t["inputSchema"]["type"] == "object" for t in TOOLS)


def test_search_docs_result_format(index):
    text = call(index, "search_docs", {"query": "rotate keys", "top_k": 2})["result"]["content"][0]["text"]
    assert text.startswith("1. guides/authentication.md:") and "[Authentication > Rotating keys]" in text


def test_read_doc_and_list_docs(index):
    assert "Retry-After" in call(index, "read_doc", {"path": "guides/rate-limits.md", "heading": "Retrying"})["result"]["content"][0]["text"]
    listing = call(index, "list_docs", {})["result"]["content"][0]["text"]
    assert "guides/authentication.md" in listing and "  - Authentication > OAuth" in listing


def test_errors_are_tool_results(index):
    assert call(index, "read_doc", {"path": "../x"})["result"]["isError"] is True
    assert call(index, "search_docs", {})["result"]["isError"] is True
    assert handle(index, {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "nope"}})["error"]["code"] == -32602
    assert handle(index, {"jsonrpc": "2.0", "id": 4, "method": "x"})["error"]["code"] == -32601
    assert handle(index, {"jsonrpc": "2.0", "method": "notifications/initialized"}) is None


def test_serve_parse_error(index):
    out = io.StringIO()
    serve(index, io.StringIO('garbage\n\n{"jsonrpc":"2.0","id":9,"method":"ping"}\n'), out)
    rows = [json.loads(x) for x in out.getvalue().splitlines()]
    assert rows[0]["error"]["code"] == -32700 and rows[1]["result"] == {}


def test_cli_search(capsys):
    assert main(["search", "oauth refresh token", "--root", str(EXAMPLES)]) == 0
    assert "guides/authentication.md" in capsys.readouterr().out
    assert main(["search", "zzzz", "--root", str(EXAMPLES)]) == 1
    assert main(["search", "x", "--root", "/no/such/dir"]) == 2


def test_cli_search_rst(capsys):
    assert main(["search", "junction", "--root", str(EXAMPLES)]) == 0
    result, excerpt = capsys.readouterr().out.splitlines()
    assert result.startswith("1. timetable.rst:11  [Timetable > Weekdays > Express services]")
    assert excerpt.strip() == "The dawn express skips the junction."


def test_stdio_subprocess_roundtrip():
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "search_docs", "arguments": {"query": "429"}}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
            "name": "read_doc", "arguments": {
                "path": "timetable.rst", "heading": "Timetable > Weekdays > Express services",
            },
        }},
    ]
    proc = subprocess.run([sys.executable, "-m", "docs_search", "serve", "--root", str(EXAMPLES)],
                          input="\n".join(json.dumps(m) for m in msgs) + "\n", capture_output=True, text=True, timeout=30)
    rows = [json.loads(x) for x in proc.stdout.splitlines()]
    assert [r["id"] for r in rows] == [1, 2, 3]
    assert "rate-limits.md" in rows[1]["result"]["content"][0]["text"]
    assert rows[2]["result"]["content"][0]["text"].splitlines() == [
        "Express services", "^^^^^^^^^^^^^^^^", "", "The dawn express skips the junction.",
    ]
    assert "indexed 4 docs" in proc.stderr
