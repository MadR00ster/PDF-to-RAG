# Serving the corpus over MCP

Read before changing the server, the index, or what a tool returns.

Chunking and metadata only pay off when something can retrieve them. Two
scripts turn a converted corpus into a server any MCP client
(VS Code/Copilot, Claude Code, Cursor) can query:

```bash
python scripts/build_search_db.py --root <corpus> --emit-vscode-config
python scripts/mcp_smoke_test.py --db <corpus>/mcp-index.sqlite3
```

The first writes one SQLite FTS5 index plus a `.vscode/mcp.json`; the second
drives every tool as a client does. Collections are discovered from disk,
so nothing is hardcoded per corpus.
Every tool is declared read-only (`readOnlyHint`, with a title), so a client that
honours MCP's tool annotations can skip its confirmation prompt.

**The SDK speaks the protocol.** `mcp_server.py` defines tools and hands them to
the official MCP Python SDK, which owns messages, version negotiation, stdio and
Streamable HTTP. A new protocol version arrives by upgrading the SDK, not by
changing the server. Three things keep that true:

- The requirement (`SDK_REQUIREMENT`) takes any 2.x release. The next major
  version may rename what the server calls, so it waits for a person; Dependabot
  opens the pull request. The requirement is also in `requirements.txt` and in
  the script block `uv run` reads; test_10c holds them together.
- The smoke test fails unless the connection settles on the newest version the
  installed SDK knows, and it connects a second time with the `initialize`
  handshake that clients from before 2026-07-28 use.
- CI runs weekly with the newest packages.

What is the server's own is around the protocol: static bearer tokens (the SDK's
sign-in is OAuth, which needs an issuer), one origin check for every route, and
`GET /health`. SDK imports stay inside the functions that serve, so the scripts
that import this file for its search do not need it. Tools block (SQLite, page
rendering), so each call runs on a worker thread with its own connection to the
index, closed when the call ends. Closing stdin ends the server without waiting
for calls in flight, so a script that pipes requests in must read each reply
before it closes the pipe.

**`--install` is how a person gets the server into VS Code.** Copilot in VS Code
and Copilot CLI read `~/.copilot/mcp-config.json`; the entry there names a Python
that has the SDK, in `~/.pdf-to-rag/env-N`. An environment is never changed once
made: a running server holds its files open, and on Windows pip would fail
halfway, so `--upgrade` makes the next one and repoints the entries. The server
is started through the entry before it is registered. A server started by a
Python without the SDK (an older `.vscode/mcp.json` that says `python`) hands
over to that environment if there is one, and otherwise says to run `--install`.

**The corpus folder serves itself.** `--emit-vscode-config` copies
`mcp_server.py` beside the index and writes every path in `.vscode/mcp.json`
relative to the workspace folder. A config that names this checkout by path
works on one machine, and a corpus in a synced folder is opened on several;
the server is one file, so shipping it with the index costs nothing, and
`--install` fetches what it needs on the other machine. Later builds of the index
the copy serves (the default `mcp-index.sqlite3`, or the one `.vscode/mcp.json`
opens with the copy) refresh it, which also keeps the server and the index it
reads on the same schema. Any other index (`--out` a scratch or candidate path,
to try a build or to score it first, beside the live index or not) leaves the
copy alone; `update_corpus.py` refreshes it only once its candidate has
replaced the live index.
Do not edit the copy. The server reads figures and PDFs from the folder its
index is in, not from the path the index was built at. Tools: `search_docs`, `get_section`,
`lookup_entity`, `explain_log`, `check_script`, `list_documents`, `get_toc`, `compare_versions`,
`get_figure`, `get_page_image`.

**A script in, its names checked.** `check_script` reads a Tcl script (comments,
continuations, quotes, braces, `[...]` and the bodies of `if`, `foreach`,
`proc`, `catch`, `switch` and the like; not variable values), lists every
command and option it uses, and checks each against the reference entries of the
edition in use: a command no entry has is reported with the nearest names, or
with the edition that does have it; an option its command's entry does not show
is reported with the nearest ones; an abbreviation is accepted and listed. Each
finding carries its line, and each documented command its document and pages.
Three limits are stated in its output: an option is taken from the `-words` in
the entry's text, so one that appears there only in another command's example
passes; a command several manuals share is checked against all of them together
(and an option only some show is listed), so pass `document` when the script is
for one tool; and a name used as a command that is an entry only in a variables,
messages or rules reference is not counted as documented.

**A log in, the entries out.** `explain_log` takes pasted tool output, finds
every message code (`GDT-082`) and every design rule named after the word
"Rule" (`Warning: Rule S29 ... was violated 32 times`), and returns each one's
entry, errors first, with what no manual here documents listed rather than
guessed at. A bare id with no "Rule" before it is not taken: in a log, `D5` is
as likely a net. A rules manual titles its entries `DRC Rule C1`; that title
stays the entry's name, and `lookup_entity` and `explain_log` also answer for
`C1` and `Rule C1`, the way the tool and the engineer say it.
The index is a **snapshot** —
rebuild after any conversion or enrichment, or the server keeps answering from
the corpus as it used to be.

**Lexical, not embeddings**, because real queries are identifiers and error
strings: `set_widget_configuration`, `-widget_count`, `C23 DRC`. A vector index
would add a dependency, a rebuild cost and an API key to blur them.

Retrieval decisions worth carrying to any implementation, each of which came
from watching bad results or measuring them rather than from theory:

- **Rewrite queries before FTS5 sees them.** `_` and `-` are token separators
  and stray quotes are a syntax error, so each term becomes a quoted phrase.
  Combine terms, never words: `"set scan configuration"` must stay one phrase.
- **Drop stopwords, then rank by OR whenever AND comes up short.** FTS5 ANDs
  everything and agents ask questions: "how do I define a clock" must not
  require "how". Falling back only when AND found *nothing* let one weak chunk
  that happened to hold every word stand in for the answer; falling back
  whenever AND returns less than a page took hit@5 from 82% to 89%.
- **Stem.** Questions say "options" and "toggling" where manuals say "option"
  and "toggle". Porter stemming lifted reworded questions from 55% to 73% hit@5
  and cost no identifier lookup.
- **Demote front matter.** A contents page lists every heading in the document,
  so it outranks the real one — "DRC Rule C23 . . . 151" beating rule C23.
- **Cap hits per document**, or one large reference fills every result page.
- **Search one edition per manual.** The cap is per document and editions are
  separate documents, so it does nothing to stop three releases of one manual
  taking fifteen places with the same answer. See `editions.md`.

**A partial index must say so.** This is the failure that looks like a correct
answer: search returns "no matches" for something the corpus does cover, and
nothing on screen says the shelf was half empty. The build refuses to exit 0
and names the unreadable files; the server reports per-document coverage and
warns on every result until the index is whole.

**So must a stale one.** The same failure arrives a rebuild later: the index
answers confidently from manifests that have since changed. The build records
each manifest, `figures.json` and `current_versions.json` by size, time and
SHA-256, and the server compares them with the disk, again every 30 seconds
while they still match. A changed file, a document folder or `figures.json`
the index does not know, or a pins file that appeared adds "Stale index" to every search and `list_documents` answer until
the index is rebuilt. An index built before this, or copied without its corpus,
says nothing, since there is nothing to compare.
