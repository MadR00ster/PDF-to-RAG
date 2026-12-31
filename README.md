# PDF-to-RAG

Turn a folder of PDF manuals into a corpus a language model can retrieve from
safely, and serve it to an editor over MCP.

Extracting text from a PDF is one library call. What decides whether the result
is safe to retrieve from is the metadata on each chunk: where it came from, what
page it is on, and which command or entry it documents. This repo is built
around one rule for that metadata: **either right or absent, never guessed.** A
chunk of arguments that names the wrong command is worse than one that names
none.

It is packaged as a [Claude skill](SKILL.md), and the scripts also run on their
own. [GUIDE.md](GUIDE.md) is the short version for people: what it can do and
the commands for each.

## What it produces

```
<corpus>/
  mcp-index.sqlite3                one full-text search index for the corpus
  STATUS.md                        generated: what the corpus holds and whether it is healthy
  corpus.json                      generated: the corpus's id, what created it, its build history
  <collection>/                    e.g. one folder per vendor
    new_docs/                      put new PDFs here
    source/                        PDFs that have been converted
    docs/
      index.json, README.md        catalog of the collection
      <slug>/                      one edition of one manual
        manifest.json              title, version, page count, PDF table of contents
        full.md                    the whole document
        sections/NNNN-slug.md      retrieval chunks, about 2-9 KB each
        figures.json, figures/     every figure, cropped and tied to its section
```

Each chunk carries a breadcrumb taken from the PDF's own table of contents, a
page range where the converter can supply one, and, in reference documents,
the name of the entry it belongs to.

A manual can be converted in several releases. Each is its own document with
the tool release it applies to read from the PDF's cover, search answers from
one of them per manual (the newest unless you pin another), and the rest are
read when a question names the release in use. A manual whose cover says
"2023.1 and later" answers for the releases after it too.

## Quick start

Needs Python 3.11 or later: the MCP SDK requires it.

```bash
pip install -r scripts/requirements.txt
```

Make a corpus, put the PDFs in the `new_docs/` folder it prints, then build it
and set it up in VS Code:

```bash
python scripts/corpus.py new my-corpus --collection vendor
python scripts/corpus.py update my-corpus -- --dry-run
python scripts/corpus.py update my-corpus
python scripts/corpus.py search my-corpus "a command name or a question"
python scripts/corpus.py install my-corpus
```

Run them from this repo's folder. `search` prints what the index returns for a
question, so you can see the corpus answer before any editor is set up.
[GUIDE.md](GUIDE.md) walks through each of these: what a good run prints, what
to do when a PDF is held, adding a newer release, removing a document.

`new` makes the corpus under `~/pdf-to-rag/corpora/`, outside this checkout,
and `update` runs `update_corpus.py` on it by name ("Managing corpora" below);
what follows the bare `--` is passed on to that script.
A corpus anywhere else works the same by path: put the PDFs in `new_docs/`
inside a collection folder inside a corpus folder
(`my-corpus/vendor/new_docs/`), then run the commands below. Its first build
registers it under its folder's name, so give the folder a name no other
corpus has: every command that takes a name also takes a path, and needs one
when two corpora share a name.

```bash
python scripts/update_corpus.py my-corpus --dry-run
python scripts/update_corpus.py my-corpus --emit-vscode-config
python my-corpus/mcp_server.py --install      # use it in VS Code
```

The first command prints the plan and changes nothing. The second converts
every waiting PDF, checks the new documents, and builds the search index. It
replaces the old index only if the new one passes the smoke test. Run it again
whenever new PDFs arrive. With `--questions eval/questions.jsonl` it also
refuses a new index that scores lower on those questions than the old one
(`--accept-regression` takes it anyway). Each step is printed as the command it
runs, and a report on one screen ends the run.

It stops instead of guessing. A PDF it cannot decide about stays in
`new_docs/`, and the report says what it needs: a title the PDF does not
confirm, a mixed or unclear document shape, or a prose manual given
`convert_docling.py` while Docling is not installed. Prose goes through
`convert_manual.py` unless told otherwise; `--prose-converter convert_docling`
(or `"converter"` in `--titles`) names the fallback for a document the light
path fails `check_corpus.py --strict` on. Give those decisions in a JSON file
passed with `--titles` and run it again:

```json
{"guide.pdf": "Widget User Guide",
 "commands.pdf": {"title": "Widget Command Reference", "command_level": 2}}
```

The keys are the PDFs' filenames. `command_level` is how deep in the PDF's
bookmarks a reference's entries sit (1 is the top level); give it only when
the report says the level is in doubt, with the level the report lists.
`shape`, `version`, `doc_id` and `converter` go in the same way.

A failing check stops the run before the index is touched. It never replaces
or deletes a converted document. `python scripts/update_corpus.py --help` has
the rest.

### The same, step by step

The command above runs these scripts in this order. Run them yourself to
watch or redo one step. The paths here are written as if `my-corpus/` were in
the current folder; give the real path to yours. For each PDF:

```bash
python scripts/pick_extractor.py my-corpus/vendor/new_docs/*.pdf
```

That reports whether a document is prose or a reference (one entry per command,
part, error code or design rule) and names the converter to use:

```bash
python scripts/convert_manual.py my-corpus/vendor/new_docs/guide.pdf --title "Widget User Guide"
python scripts/convert_manual.py my-corpus/vendor/new_docs/commands.pdf --title "Widget Command Reference"
```

`pick_extractor.py` may name `rebuild_reference.py` for a reference:
`convert_manual.py` runs that same conversion when the document is one. Each
converter writes `my-corpus/vendor/docs/<slug>/` and then moves the PDF to
`my-corpus/vendor/source/`, and prints the slug: the PDF's filename, with the
version from its cover added when it has one (`guide-2025-1`).

Then, for the collection:

```bash
python scripts/enrich_chunks.py my-corpus/vendor --only guide
python scripts/extract_figures.py my-corpus/vendor
python scripts/ocr_figures.py my-corpus/vendor
python scripts/build_index.py my-corpus/vendor
python scripts/check_corpus.py my-corpus/vendor
```

`enrich_chunks.py` is for prose documents only, and `--only` takes the slug.
`ocr_figures.py` needs Tesseract's language data and stops without it; skip
that step if you have none, as `update_corpus.py` does. `check_corpus.py` is read-only and should print no
`FAIL` lines.

Build the search index and connect an editor:

```bash
python scripts/build_search_db.py --root my-corpus --emit-vscode-config
python scripts/mcp_smoke_test.py --db my-corpus/mcp-index.sqlite3
python scripts/corpus_status.py my-corpus
```

The first command also copies `mcp_server.py` into `my-corpus/` and writes
`my-corpus/.vscode/mcp.json` with paths relative to that folder, so the corpus
can be synced to another machine and served there. Run
`python my-corpus/mcp_server.py --install` once on each machine ("Install it in
VS Code" below); the `.vscode/mcp.json` serves VS Code versions from before
Copilot had a configuration file of its own, and only while the corpus is the
open folder. For another client, register the command `python my-corpus/mcp_server.py` as a
stdio server; it reads the index beside it. The index is a snapshot: rebuild it
after any conversion, which also refreshes the server copy.

`STATUS.md` at the corpus root is a generated page for someone who opens the
folder on another host, or a teammate, and has no tools to run. Per collection
it has a table with one row per document (version, current or superseded,
converter, chunks, share of chunks with pages, figures, the checker's status),
what is waiting (PDFs in `new_docs/`, PDFs set aside in `superseded.json`, PDFs
no document accounts for), the search index (when and from which scripts release and commit
it was built, its search flags, and whether it is **stale**: a manifest newer
than it, or a document on disk it lacks or one it holds that is gone), and the
checker's failures and warnings. It holds relative paths only and is sorted, so
a run on an unchanged corpus leaves the file untouched. `update_corpus.py`
rewrites it as the last step of every real run, including one that stopped or
holds PDFs; `build_search_db.py` rewrites it after writing the index the corpus
serves (never for a scratch build or `update_corpus.py`'s candidate;
`--no-status` skips it). `corpus_status.py <corpus>` runs it alone, `--pdf`
samples PDF content too, and `--eval-result run.json` (from `eval_search.py
--json`) adds the scores, which appear nowhere else on the page. Do not edit it.

`convert_manual.py` puts a page range on every chunk of a prose manual, and is
the default for prose: with `enrich_chunks.py` it passed `check_corpus.py
--strict` on five of five manuals where `convert_docling.py` passed two
(`references/retrieval-measurement.md`, "Docling against the prose path").
`convert_docling.py` is the fallback for a document the light path fails
`--strict` on: it adds breadcrumbs anchored to the PDF's table of contents,
each with a confidence. It needs Docling, a multi-gigabyte install that is
deliberately left out of `requirements.txt`: `pip install docling`.

To add a newer release of a manual later, drop its PDF in `new_docs/` and
convert it the same way. It becomes the edition search answers from; the older
one stays answerable by version. The two are editions of one manual only if
they get the same `doc_id`, which is the filename without its version:
`guide_2024.1.pdf` and `guide_2025.1.pdf` both give `guide`, `guide-new.pdf`
does not. The dry run shows each PDF's `doc_id`; set it with `"doc_id"` in
`--titles`, or `--doc-id` on the converter. To keep answering from the older release, pin
it in `my-corpus/vendor/current_versions.json`:

```json
{"guide": "2025.1"}
```

`python scripts/editions.py status my-corpus` shows every manual, its editions
and which one is current. Rebuild the index after changing a pin.

[SKILL.md](SKILL.md) has the full workflow, the reasons behind each step, and
what to do when the input is not a flat folder of PDFs.

## What the MCP server does

`scripts/mcp_server.py` serves the index to VS Code, Cursor, Claude Code or any
other MCP client over stdio. The protocol is the official
[MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)'s, so the
server speaks whatever versions the installed SDK does, the newest and the
older ones clients still use. No API key, and no network once installed.

### Install it in VS Code

Once the index is built, run this on the machine you use VS Code on:

```bash
python scripts/corpus.py install my-corpus
```

That copies `mcp_server.py` beside the index if it is not there and runs
`python my-corpus/mcp_server.py --install`, which is the command to use on a
machine that has the corpus folder and not this repo.

There is no JSON to edit. It needs Python 3.11 or later, and it:

1. makes a private Python environment in `~/.pdf-to-rag/` with the MCP SDK and
   PyMuPDF in it, leaving your own Python alone;
2. starts the server from there and checks that it answers;
3. registers it in `~/.copilot/mcp-config.json` (or `$COPILOT_HOME`), which
   GitHub Copilot in VS Code and Copilot CLI read, for every workspace. Your
   other servers there are left as they are.

A teammate handed the corpus folder runs the same command on their machine. For
a Remote, WSL or Dev Container window, run it there, not on your desktop.

| | |
|---|---|
| move to the newest MCP SDK | `python my-corpus/mcp_server.py --install --upgrade` |
| remove it | `python my-corpus/mcp_server.py --uninstall` |
| index somewhere else | add `--db <index>` |

An upgrade makes a new environment, points every corpus installed this way at
it, and names the old one so that you can delete it.

| tool | returns |
|---|---|
| `search_docs` | BM25-ranked sections with document, breadcrumb and page |
| `get_section` | the full text of one section, optionally with its neighbours; with `query`, only the passages of a long section that match it |
| `lookup_entity` | one command, function, error code or DRC rule, reassembled from all its chunks |
| `explain_log` | every message code and DRC rule a pasted tool log names, errors first, each with its entry and page |
| `check_script` | every command and option a Tcl script uses, checked against the reference entries: unknown ones with line numbers and nearest names, known ones with document and page |
| `list_documents` | the catalog, with versions and coverage |
| `get_toc` | one document's table of contents |
| `compare_versions` | what two editions of a manual add, remove or word differently |
| `get_figure` | a figure as an image, with its caption and section |
| `get_page_image` | one page of the source PDF as an image |

The server retrieves; the client's model reads and answers. A shared server
that writes the answer itself is planned, not built: see
[ROADMAP.md](ROADMAP.md).

**For several people on one machine,** it can listen over HTTP (MCP's
Streamable HTTP) instead of being started by each editor:

```bash
PDF_TO_RAG_TOKEN=<token> python scripts/mcp_server.py --db my-corpus/mcp-index.sqlite3 --http 0.0.0.0:8765
python scripts/mcp_server.py --print-client-config https://docs.example.com/mcp   # VS Code and Cursor settings
python scripts/mcp_smoke_test.py --db my-corpus/mcp-index.sqlite3 --url https://docs.example.com/mcp --token <token>
```

Every request, `GET /health` included, needs `Authorization: Bearer <token>`
when a token is set (from `$PDF_TO_RAG_TOKEN`, or one per line of `--token-file`;
16 characters at least). It refuses to listen beyond the loopback address
without one, refuses a browser's cross-origin requests unless `--allow-origin`
names them, and gives each call its own read-only database connection. It has
no TLS, and no time limit on a client that sends its request slowly: put a
reverse proxy in front. Restart it after `update_corpus.py` replaces the index.

To find out how it does on what people really ask, start it with
`PDF_TO_RAG_LOG=<file>` in its environment (the `env` block of `.vscode/mcp.json`
or `.mcp.json`). It then appends one JSON line per tool call (time, tool,
arguments, sections returned, characters, latency; over HTTP also `token_id`,
the first eight hex characters of the SHA-256 of the bearer token, which tells
one person's token from another's and cannot be turned back into it) and logs
nothing otherwise.
The file holds what was searched for and any log pasted into `explain_log`, so
keep it private. `triage_log.py` turns the logged searches you mark hit or miss
into `real` questions for `eval_search.py`; `eval_answers.py` runs questions
through `claude -p` and grades the answers. See "Real use: log, triage, answer"
in [references/evaluation-workflow.md](references/evaluation-workflow.md).

### Connecting a corpus to Claude chat

**The Claude desktop app** starts the server itself, over stdio, as VS Code
does. Choose Settings > Developer > Edit Config. It opens
`%APPDATA%\Claude\claude_desktop_config.json`. Add the corpus's copied
`mcp_server.py` under `mcpServers`:

```json
{
  "mcpServers": {
    "my-corpus": {
      "command": "python",
      "args": ["C:\\corpora\\my-corpus\\mcp_server.py",
               "--db", "C:\\corpora\\my-corpus\\mcp-index.sqlite3"],
      "env": {"PDF_TO_RAG_LOG": "C:\\corpora\\calls.jsonl"}
    }
  }
}
```

- Every path is absolute. The app does not expand `${workspaceFolder}`, which
  is a VS Code variable.
- `env` is optional; `PDF_TO_RAG_LOG` is the call log described above.
- If `python` is not on the PATH the app sees, give the full path to
  `python.exe` as the `command`.
- That Python needs the MCP SDK, unless `mcp_server.py --install` has been run
  on this machine: the server then uses the environment that made.
- Quit the app completely, the tray icon included, and open it again. The
  server then appears under the `+` menu at the bottom of the chat box
  (Connectors). If it does not, `%APPDATA%\Claude\logs\mcp-server-my-corpus.log`
  holds its error output.

**claude.ai in the browser** cannot use that entry: Anthropic's help article
says servers configured in `claude_desktop_config.json` are not available on
claude.ai. It needs a custom connector, which is a remote server. Claude
reaches the server from Anthropic's cloud, not from your machine, so it must
be on the public internet over HTTPS (Streamable HTTP) and let Anthropic's IP
ranges in. A server reachable only on a company network or VPN will not
connect. That is `mcp_server.py --http` behind a TLS reverse proxy (the
sketch is in [ROADMAP.md](ROADMAP.md)). Custom connectors are on every plan;
on Team and Enterprise only an owner can add one.

For sign-in, a connector offers OAuth, no sign-in, or request headers. This
server has no OAuth, and "no sign-in" would leave it open to anyone with the
URL, so request headers are the fit: add `Authorization` with the value
`Bearer <token>` typed in full, as in `PDF_TO_RAG_TOKEN`. Anthropic marks
request headers a beta available to a limited set of organizations; if the
dialog has no such section, your organization does not have it. Settings
cannot be edited after a connector is added; remove it and add it again.

Not confirmed: that a given organization has request headers, and that
`mcp_server.py --http` completes claude.ai's connection. Nothing here has been
tried against claude.ai. Check Anthropic's current
[custom connector](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp)
article before relying on it.

## Managing corpora

Corpora live outside this checkout, so three records say which is which and
what built it. Each is kept where it cannot drift from what it describes.

- **The release.** [VERSION](VERSION) holds this repo's release. Every
  converter writes it, with the checkout's git commit and whether the scripts
  had uncommitted changes, into the manifest's `converter` (`code_version`,
  `code_commit`, `code_dirty`); `build_search_db.py` writes the same into the
  index's `meta` table, and `STATUS.md` shows it. Raise `VERSION` with any
  change that alters what a conversion or an index holds.
- **`corpus.json`** at the corpus root: an id that stays with the corpus when
  it is moved or copied, its name, the release that created it, and a history
  of each conversion and each build of the served index, with the release that
  ran. It holds no path of the machine it is on. A scratch build, a dry run and
  a run that changes nothing leave it alone.
- **The registry**, `~/.pdf-to-rag/corpora.json`: where the corpora on this
  machine are. Pointers only: delete it and `corpus.py scan` finds them again.
  `PDF_TO_RAG_REGISTRY` names another file, or `off` to keep none.

`build_search_db.py` and `update_corpus.py` write the last two for any corpus
whose served index they build, wherever its folder is; a corpus with no
`corpus.json` gets one then. Neither can fail a build: a record that cannot be
written is one line on stderr.

`scripts/corpus.py` works on corpora by name:

| command | does |
|---|---|
| `new <name>` | makes `~/pdf-to-rag/corpora/<name>/<collection>/new_docs/` (`PDF_TO_RAG_CORPORA` names another folder, `--path` another place, `--collection` the collections), writes `corpus.json` and registers it |
| `list` | one row per corpus: documents, PDFs waiting, the index and whether it is stale, the release that built it and how that stands to this checkout (`current`, `behind`, `ahead`, `differs`), the checker's counts from `STATUS.md`, whether an editor here serves it, and when its call log was last written. `--refresh` rewrites each `STATUS.md` first, `--json` gives the rows |
| `list --html [FILE]` | the same table as one static page, `STATUS.html` in the corpora folder by default. Once it exists, every `corpus.py` command that changes something rewrites it |
| `status <name>` | one corpus in detail, with the last lines of its history |
| `update <name>`, `update --all` | `update_corpus.py` on one corpus or each; options after `--` are passed on |
| `outdated [name]` | documents whose manifest names an earlier release than this checkout's (`--since VERSION` for another), and those converted before releases were recorded |
| `search <name> <question>` | what the server's `search_docs` returns for a question, printed here; `--limit N` |
| `install <name>` | the corpus's `mcp_server.py --install`, copying the server beside the index first if it is not there; `--upgrade`, `--uninstall` |
| `add <path>` | registers a corpus that exists; one built before `corpus.json` gets its record |
| `scan <folder>` | registers every corpus under a folder and mends the path of one that moved |
| `forget <name>` | removes it from the registry |

No command deletes a corpus or a document.

## Using it as a Claude skill

Clone the repo into a skills folder, for example `~/.claude/skills/pdf-to-rag/`.
Claude then loads `SKILL.md` when asked to make PDFs searchable, build a
knowledge base from documents, or diagnose a corpus whose retrieval returns
useless fragments.

## Scripts

| script | use |
|---|---|
| `corpus.py` | every corpus on this machine by name: make, list, update, search, find outdated documents, install |
| `update_corpus.py` | every step below, for whatever waits in `new_docs/`, gated on the checker, the smoke test and the eval |
| `pick_extractor.py` | inspect a PDF and recommend a converter (prose: `convert_manual.py`) |
| `convert_manual.py` | PDF to chunks with page numbers, prose or reference by its outline (pymupdf4llm) |
| `convert_docling.py` | fallback for a prose PDF the light path fails `--strict` on: chunks with page numbers and TOC-anchored breadcrumbs (Docling) |
| `rebuild_reference.py` | reference PDF to chunks with pages and entry names (what `convert_manual.py` runs for a reference) |
| `enrich_chunks.py` | strip page headers and footers, add breadcrumbs |
| `extract_figures.py`, `ocr_figures.py` | crop figures; read the words in raster ones |
| `build_index.py` | regenerate a collection's catalog |
| `editions.py` | list editions and pins; add versions to an older corpus; move its PDFs into `source/` |
| `check_corpus.py` | check any converted document against the output contract |
| `build_search_db.py` | corpus to one SQLite FTS5 index |
| `corpus_status.py` | write `STATUS.md` at the corpus root: documents, what waits, the index and whether it is stale, what the checker found |
| `export_chunks.py` | every chunk as one JSON line, for a vector store or another pipeline |
| `mcp_server.py`, `mcp_smoke_test.py` | serve the index; test the server end to end |
| `sample_sections.py`, `eval_search.py` | build a question set; score search against it |
| `triage_log.py` | turn the server's call log into `real` questions by marking searches hit or miss |
| `eval_answers.py` | run questions through `claude -p` with the server alone and grade the answers, with tokens used |

## Measured, on one real corpus

24 vendor manuals, 23,856 pages, scored on 76 questions written against
sampled sections:

- Right section first: 71%. In the top five: 92%.
- Questions naming an identifier: 100% in the top five. Questions deliberately
  reworded to avoid the manual's terms: 73%.
- A small embedding model with rank fusion lowered the top-five rate to 88%,
  so the index stays lexical.

Method and numbers are in
[references/retrieval-measurement.md](references/retrieval-measurement.md). The
extractor comparison is in
[references/extractor-benchmark.md](references/extractor-benchmark.md), and the
catalog of ways a corpus goes wrong is in
[references/failure-modes.md](references/failure-modes.md).

## Limits

- Search is lexical. A question phrased in words the documents never use can
  miss.
- The scripts expect a flat folder of PDFs per collection. They do not read
  HTML help folders.
- Comparing two releases reports what the manuals say, line for line. It is
  not a release note, and it has not been scored against a test set yet.
- PDFs with no text layer need OCR first.
- 76 questions is a small test set, and most were written by someone who had
  just read the answer.

## Tests

```bash
python -m unittest discover -s tests -v    # the whole suite
python tests/run_each.py                   # every test alone, in its own process
```

Plain `unittest`, one file per area: converters, server, figures, checker,
editions, logs, update, `check_script`, HTTP, `--install` and the corpus registry. The fixture PDFs are generated
with a known table of contents, so nothing is checked in. Run it before
changing a converter.
GitHub Actions runs it on Linux and Windows, with Python 3.11 and 3.13,
on every push, and once a week against the newest packages, so an MCP SDK
release that breaks something shows up without one.

## Licence

GPL-3.0. See [LICENSE](LICENSE). The licence covers this code, not the
documents you convert with it: check that you may redistribute or serve those.
