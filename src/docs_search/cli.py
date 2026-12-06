"""Command line: run the MCP server, or search from the terminal."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .index import DocsError, DocsIndex, snippet
from .server import serve


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="mcp-server-docs-search", description="MCP server that lets AI coding agents search your local Markdown docs (BM25, no dependencies).")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command")
    s = sub.add_parser("serve", help="Run the MCP server on stdio (default)")
    s.add_argument("--root", default=".", help="Docs directory to index (default: current directory)")
    s.add_argument("--exclude", action="append", default=None, help="Glob of docs to skip (repeatable)")
    q = sub.add_parser("search", help="Search from the terminal (no MCP client needed)")
    q.add_argument("query")
    q.add_argument("--root", default=".")
    q.add_argument("--exclude", action="append", default=None)
    q.add_argument("-k", "--top-k", type=int, default=5)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        index = DocsIndex(Path(getattr(args, "root", ".")), getattr(args, "exclude", None))
    except DocsError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.command == "search":
        hits = index.search(args.query, args.top_k)
        if not hits:
            print("No matching sections.")
            return 1
        for rank, (score, sec) in enumerate(hits, 1):
            print(f"{rank}. {sec.path}:{sec.start_line}  [{sec.heading or '(top of file)'}]  score={score:.2f}")
            print(f"   {snippet(sec, args.query, 160)}")
        return 0
    print(f"mcp-server-docs-search: indexed {len(index.doc_paths)} docs, {len(index.sections)} sections under {index.root}", file=sys.stderr)
    serve(index)
    return 0
