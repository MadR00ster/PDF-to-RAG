#!/usr/bin/env python3
"""
End-to-end check of mcp_server.py against a built index.

Spawns the server the way an editor does and drives every tool through the
official MCP SDK's own client, on the newest protocol version that SDK knows;
then connects again as a client from before 2026-07-28 does, with the
`initialize` handshake. Nothing is hardcoded about the corpus: the probe terms
come out of the index itself, so this works on any corpus the skill produces.

  python scripts/mcp_smoke_test.py --db <corpus>/mcp-index.sqlite3
  python scripts/mcp_smoke_test.py --db ... -v     # print each tool's output
  python scripts/mcp_smoke_test.py --db ... --server <corpus>/mcp_server.py
                                                   # the copy beside an index
  python scripts/mcp_smoke_test.py --db ... --url https://docs.example.com/mcp --token <token>
                                                   # a server already running over HTTP

With --url the server is not started: the same checks run against it. --db is
still needed, to take the probe terms from, and must be a copy of the index it
serves. The token may come from $PDF_TO_RAG_TOKEN instead.

Exit code is 0 only if every check passed, so it can gate a rebuild.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
from contextlib import asynccontextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVER = HERE / "mcp_server.py"

sys.path.insert(0, str(HERE))
from _common import utf8_console  # noqa: E402
from mcp_server import require_sdk  # noqa: E402

require_sdk()
import anyio  # noqa: E402
import httpx2  # noqa: E402 -- the SDK's HTTP library, installed with it
from mcp import Client, StdioServerParameters  # noqa: E402
from mcp.client.streamable_http import streamable_http_client  # noqa: E402
from mcp_types import Implementation  # noqa: E402
from mcp_types.version import LATEST_PROTOCOL_VERSION  # noqa: E402

utf8_console()

failures: list[str] = []


@asynccontextmanager
async def connect(args: argparse.Namespace, db: Path, mode: str = "auto"):
    """The SDK's client, connected to the server under test. `auto` settles on
    the newest protocol version both sides know; `legacy` shakes hands with
    `initialize`, as clients did before 2026-07-28."""
    options = {"mode": mode, "read_timeout_seconds": 60, "client_info": Implementation(name="smoke", version="1")}
    if args.url:
        token = args.token or os.environ.get("PDF_TO_RAG_TOKEN")
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        async with (httpx2.AsyncClient(headers=headers, timeout=60) as http,
                    Client(streamable_http_client(args.url, http_client=http), **options) as client):
            yield client
    else:
        # The probes below are not anyone's questions. A call log the user's
        # shell has switched on must not collect them among the real ones.
        env = {k: v for k, v in os.environ.items() if k != "PDF_TO_RAG_LOG"}
        async with Client(StdioServerParameters(command=sys.executable, args=[str(args.server), "--db", str(db)],
                                                env=env), **options) as client:
            yield client


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}" + (f" — {detail}" if detail and not ok else ""))
    if not ok:
        failures.append(label)


def probes(db: Path) -> dict:
    """Pull real terms out of the index so the checks suit this corpus."""
    con = sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    out = {"entity": None, "collection": None, "figure": None, "editions": False, "latest": None,
           "latest_collection": None, "log_line": None}
    if "doc_id" in {r["name"] for r in con.execute("PRAGMA table_info(documents)")}:
        out["editions"] = True
        # The newest edition of a manual that has several, by its own slug. A
        # doc_id would mean the current edition, which a pin may make the
        # earliest -- nothing to compare it with, in a healthy corpus -- and
        # two collections may share one.
        row = con.execute(
            "SELECT slug, collection FROM documents WHERE is_latest = 1 AND (collection, doc_id) IN"
            " (SELECT collection, doc_id FROM documents GROUP BY collection, doc_id HAVING COUNT(*) > 1)"
            " LIMIT 1").fetchone()
        if row:
            out["latest"], out["latest_collection"] = row["slug"], row["collection"]
    # Probe terms come from current editions, because that is what a search
    # without a document reads: a heading that exists only in an edition a
    # pin has set aside would fail a corpus with nothing wrong with it.
    # A document is named with its collection: two may each have one slug.
    current = (" AND (collection, slug) IN (SELECT collection, slug FROM documents WHERE is_current = 1)"
               if out["editions"] else "")
    row = con.execute("SELECT slug, collection, title FROM documents WHERE 1 = 1" + current
                      + " ORDER BY section_count DESC LIMIT 1").fetchone()
    out["document"], out["doc_collection"] = row["slug"], row["collection"]
    out["title_word"] = (row["title"].split() or ["the"])[0]
    row = con.execute("SELECT name FROM entities WHERE 1 = 1" + current + " LIMIT 1").fetchone()
    if row:
        out["entity"] = row["name"]
    # A message code or DRC rule as a log prints it, for explain_log.
    for (name,) in con.execute("SELECT name FROM entities WHERE 1 = 1" + current):
        rule = re.match(r"^(?:DRC\s+)?[Rr]ule\s+([A-Z]{1,3}\d{1,4})$", name)
        if rule:
            out["log_line"] = (f"Warning: Rule {rule.group(1)} was violated 2 times.", rule.group(1))
            break
        if re.match(r"^[A-Z][A-Z0-9]{1,9}-\d{2,5}$", name):
            out["log_line"] = (f"Error: something failed ({name})", name)
            break
    row = con.execute("SELECT DISTINCT collection FROM documents LIMIT 1").fetchone()
    if row:
        out["collection"] = row["collection"]
    row = con.execute("SELECT heading FROM chunks WHERE length(heading) > 12" + current + " LIMIT 1").fetchone()
    out["phrase"] = row["heading"] if row else out["title_word"]
    try:
        row = con.execute("SELECT id FROM figures ORDER BY id LIMIT 1").fetchone()
        out["figure"] = row["id"] if row else None
    except sqlite3.OperationalError:
        pass  # an index built before figures existed
    con.close()
    return out


async def drive(args: argparse.Namespace, db: Path, p: dict) -> None:
    """Every check: all of them on the newest protocol version, and that a
    client using the older handshake is served too."""
    async with connect(args, db) as client:
        check(f"speaks MCP {LATEST_PROTOCOL_VERSION}, the newest this SDK knows",
              client.protocol_version == LATEST_PROTOCOL_VERSION, f"settled on {client.protocol_version}")
        await check_tools(client, p, args.verbose)

    print("\nOlder clients:")
    async with connect(args, db, mode="legacy") as client:
        check(f"initialize (MCP {client.protocol_version})", bool(client.server_info and client.server_info.name))
        await client.send_ping()
        check("tools/list", bool((await client.list_tools()).tools))
        result = await client.call_tool("list_documents", {})
        check("list_documents({})", not result.is_error, str(result.content)[:160])


async def check_tools(client: Client, p: dict, verbose: bool) -> None:
    async def tool(name: str, tool_args: dict, expect: str, expect_error: bool = False) -> None:
        result = await client.call_tool(name, tool_args)
        body = "\n".join(c.text for c in result.content if c.type == "text")
        ok = bool(result.is_error) == expect_error and expect.lower() in body.lower()
        check(f"{name}({json.dumps(tool_args, ensure_ascii=False)[:70]})", ok, body[:160])
        if verbose and body:
            print("\n" + "\n".join("      " + l for l in body.splitlines()[:40]) + "\n")

    async def image_tool(name: str, tool_args: dict) -> None:
        """An image tool must return exactly one PNG, not just text about one."""
        result = await client.call_tool(name, tool_args)
        text = "\n".join(c.text for c in result.content if c.type == "text")
        if result.is_error and "needs PyMuPDF" in text:
            print(f"  n/a   {name} (PyMuPDF is not installed for the server)")
            return
        images = [c for c in result.content if c.type == "image"]
        ok = (not result.is_error and len(images) == 1
              and images[0].mime_type == "image/png" and len(images[0].data) > 100)
        check(f"{name}({json.dumps(tool_args)[:70]})", ok, text[:160])
        if verbose and text:
            print("\n" + "\n".join("      " + l for l in text.splitlines()[:10]) + "\n")

    listed = (await client.list_tools()).tools
    names = {t.name for t in listed}
    check("tools/list", {"search_docs", "get_section", "lookup_entity", "list_documents", "get_toc",
                         "compare_versions", "get_figure", "get_page_image", "explain_log",
                         "check_script"} <= names,
          f"got {sorted(names)}")
    check("every tool is declared read-only",
          bool(listed) and all(t.annotations and t.annotations.read_only_hint and t.title for t in listed))

    print("\nTools:")
    await tool("list_documents", {}, "document(s) in the corpus")
    if p["collection"]:
        await tool("list_documents", {"collection": p["collection"]}, "document(s)")
    await tool("search_docs", {"query": p["title_word"], "limit": 3}, "result(s) for")
    await tool("search_docs", {"query": f'"{p["phrase"]}"', "limit": 2}, "result(s) for")
    doc = {"document": p["document"], "collection": p["doc_collection"]}
    await tool("search_docs", {"query": p["title_word"], **doc, "limit": 2}, "result(s) for")
    await tool("get_toc", {**doc, "max_level": 1}, "pages")
    await tool("get_section", {"section_id": 1}, "file:")
    await tool("get_section", {"section_id": 1, "context": 1}, "file:")
    if p["entity"]:
        await tool("lookup_entity", {"name": p["entity"]}, p["entity"])
        await tool("lookup_entity", {"name": p["entity"] + "zzq"}, "did you mean", expect_error=False)
    else:
        print("  SKIP  lookup_entity (this corpus has no reference documents)")
    await tool("explain_log", {"text": "all clean"}, "No message codes")
    if p["log_line"]:
        await tool("explain_log", {"text": p["log_line"][0]}, f"`{p['log_line'][1]}` · 1 line(s)")
    else:
        print("  n/a   explain_log on a code (no reference here lists message codes or DRC rules)")
    # Only Tcl's own commands: nothing to look up, and it must say so.
    await tool("check_script", {"script": "set a 1\nputs $a\n"}, "No tool commands")
    if p["entity"]:
        await tool("check_script", {"script": f"{p['entity']} -zzz_not_an_option\n"}, "1 command checked")
    if p["figure"]:
        await image_tool("get_figure", {"figure_id": p["figure"]})
    else:
        print("  n/a   get_figure (this index has no figures)")
    await image_tool("get_page_image", {**doc, "page": 1})

    print("\nEditions:")
    if not p["editions"]:
        print("  n/a   this index was built before editions were recorded")
    else:
        # A version is per manual, and one that is not here is refused
        # with the list of those that are -- never answered from another.
        await tool("search_docs", {"query": p["title_word"], "version": "1.0"}, "needs `document`", expect_error=True)
        await tool("search_docs", {"query": p["title_word"], **doc, "version": "0.0.0.1"},
             "nothing was substituted", expect_error=True)
        if p["latest"]:
            await tool("list_documents", {}, "not current")
            # Its own slug in the answer: a comparison that ran. Not the
            # wording of a finished one -- a prose manual with no bookmark
            # outline has no headings to compare, and nothing wrong with it.
            latest = {"document": p["latest"], "collection": p["latest_collection"]}
            await tool("compare_versions", latest, f"({p['latest']})")
            await tool("get_toc", {**latest, "max_level": 1}, "pages")
        else:
            await tool("compare_versions", doc, "only one edition", expect_error=True)

    print("\nError handling:")
    await tool("search_docs", {"query": "((("}, "no searchable words", expect_error=True)
    await tool("get_toc", {"document": "does-not-exist"}, "unknown document slug", expect_error=True)
    await tool("get_section", {}, "section_id", expect_error=True)
    await tool("get_figure", {"figure_id": 999999999}, "figure", expect_error=True)
    await tool("get_page_image", {**doc, "page": 0}, "page", expect_error=True)
    await tool("search_docs", {"query": "x", "collection": "nope-not-real"}, "unknown collection", expect_error=True)
    await tool("search_docs", {"query": "zzzqqxyw", "limit": 3}, "no matches")
    # One impossible word must not sink an otherwise good question -- nor
    # one built around a phrase or an identifier. Both reach FTS5 as a
    # multi-word phrase, which the OR fallback has to keep whole.
    await tool("search_docs", {"query": f"{p['title_word']} zzzqqxyw", "limit": 3}, "result(s) for")
    await tool("search_docs", {"query": f'"{p["phrase"]}" zzzqqxyw', "limit": 3}, "result(s) for")
    if p["entity"]:
        await tool("search_docs", {"query": f"{p['entity']} zzzqqxyw", "limit": 3}, "result(s) for")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--server", type=Path, default=SERVER,
                    help="the server to drive (default: the one beside this script)")
    ap.add_argument("--url", help="test a server already listening over HTTP (the /mcp address) instead of starting one")
    ap.add_argument("--token", help="bearer token for --url (default: $PDF_TO_RAG_TOKEN)")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    db = Path(args.db).resolve()
    if not db.is_file():
        print(f"No index at {db} — build it first.", file=sys.stderr)
        return 1
    p = probes(db)
    print(f"Testing {args.url or args.server} against {db.name}\n")

    try:
        anyio.run(drive, args, db, p)
    except Exception as exc:          # it would not connect, or the connection broke
        while isinstance(exc, ExceptionGroup):
            exc = exc.exceptions[0]
        check("the server answers", False, f"{type(exc).__name__}: {exc}")

    print()
    if failures:
        print(f"{len(failures)} check(s) failed:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
