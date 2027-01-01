# PDF-to-RAG: a guide for people

What this repo can do and how to use it day to day, without the reasons behind
each step. [README.md](README.md) has the detail of every command,
[SKILL.md](SKILL.md) is what an agent reads, and [HANDOVER.md](HANDOVER.md) is
for whoever changes the code.

## What it is

You give it PDF manuals. It turns them into small pieces of text that each know
which document, section and page they came from, builds one search index over
them, and serves that index to an AI assistant in your editor. The assistant
then answers questions from your manuals and cites the page.

## The words it uses

| word | meaning |
|---|---|
| corpus | one folder holding everything built from one set of PDFs: the converted documents, the search index and a status page. You can have several. |
| collection | a folder inside a corpus, usually one per vendor or product. PDFs go in its `new_docs/`. |
| document | one converted PDF, in its own folder `docs/<slug>/`. |
| slug | a document's folder name, made from the PDF's filename and its version: `guide-2025-1`. |
| edition, version | a vendor issues a manual again with each release of its product. Each converted release is an edition of that manual, and its version (`2025.1`) is read from the PDF's cover. |
| doc_id | the name the editions of one manual share: the slug without the version (`guide`). |
| pin | a line in a file that tells search to answer from an edition other than the newest. |
| shape | prose (chapters and sections) or reference (one entry per command, part, error code or rule). It decides how a PDF is converted. |
| chunk | one piece of a document, a few kilobytes. Search returns chunks. |
| breadcrumb | the line at the top of a chunk saying where it sits: `Manual › Chapter › Section`. |
| index | `mcp-index.sqlite3` at the corpus root: the search index the server reads. |
| checker | `check_corpus.py`, which tests every converted document and reports `FAIL` or `WARN` lines. |
| smoke test | a short automatic test that starts the server on a new index and calls every tool once. |
| MCP | the protocol an editor's AI assistant uses to call tools. The MCP server here is `mcp_server.py`. |
| registry | a small file in your home folder listing where your corpora are. |

## What it can do

| you want to | command |
|---|---|
| start a new corpus | `python scripts/corpus.py new <name>` |
| see every corpus on this machine | `python scripts/corpus.py list` |
| keep an overview page open in a browser | `python scripts/corpus.py list --html` |
| convert the PDFs waiting in a corpus and rebuild its index | `python scripts/corpus.py update <name>` |
| preview that without changing anything | `python scripts/corpus.py update <name> -- --dry-run` |
| do the same for every corpus | `python scripts/corpus.py update --all` |
| look at one corpus and its history | `python scripts/corpus.py status <name>` |
| ask a corpus a question in the terminal | `python scripts/corpus.py search <name> "a question"` |
| find documents converted by an older version of this repo | `python scripts/corpus.py outdated` |
| use a corpus from VS Code or Copilot CLI | `python scripts/corpus.py install <name>` |
| register a corpus built before, or on another machine | `python scripts/corpus.py add <path>` |
| find corpora after moving folders around | `python scripts/corpus.py scan <folder>` |
| take a corpus off the list (deletes nothing) | `python scripts/corpus.py forget <name>` |
| check a corpus for problems | `python scripts/check_corpus.py <corpus>` |
| see which releases of each manual a corpus holds | `python scripts/editions.py status <corpus>` |
| measure how well search answers a set of questions | `python scripts/eval_search.py --db <corpus>/mcp-index.sqlite3 --questions <file>` ([references/evaluation-workflow.md](references/evaluation-workflow.md) has how to write the file) |
| export every chunk for another system | `python scripts/export_chunks.py --root <corpus> --out chunks.jsonl` |

Once a corpus is installed in an editor, the assistant gets ten tools: search,
read a section, look up one command or error code, explain a tool log, check a
script against the reference, list documents, show a table of contents, compare
two releases of a manual, and fetch a figure or a page as an image.

## Day to day

Run every command from this repo's folder. Three things hold for all of them:

- `<name>` is a corpus's name. A path to the corpus folder works in its place,
  and is needed if two corpora have the same name.
- In `corpus.py update <name> -- --dry-run`, what follows the bare `--` is
  passed on to `update_corpus.py`, the script that does the work.
  `python scripts/update_corpus.py --help` lists every option.
- Nothing deletes a converted document. Look at the plan before a real run:
  a document converted under the wrong name stays until you delete its folder.

### Once per machine

Python 3.11 or later, then:

```bash
pip install -r scripts/requirements.txt
```

Two things are optional and not installed by that line. Tesseract's language
data lets the words inside picture figures be searched; without it that one
step is skipped and the run says so. Docling is a second converter for prose
manuals the default one fails on (`pip install docling`, several gigabytes).

### Make a corpus

```bash
python scripts/corpus.py new my-corpus --collection Acme
```

It prints the folder to put PDFs in. By default the corpus is made under
`~/pdf-to-rag/corpora/`, outside this repo, so deleting or re-cloning the repo
never touches your data. `--path` puts one somewhere else.

### Add PDFs and build

Copy PDFs into the printed `new_docs/` folder, then:

```bash
python scripts/corpus.py update my-corpus -- --dry-run
```

```bash
python scripts/corpus.py update my-corpus
```

The first prints the plan and changes nothing. Read it: for each PDF it shows
the shape, the title, the version and the `doc_id` it will use. A title taken
from the PDF can be wrong (a product name, or the first heading), and this is
the moment to correct one, with the titles file described below.

The second converts every waiting PDF, checks the result, builds a new index
and swaps it in only if it passes the smoke test. A large manual takes
minutes. Run it again whenever new PDFs arrive.

**What a good run looks like.** It ends with a report between two lines of
`=`:

```
Documents added: 2 converted now
  document            converter                    chunks  pages entity  warn
  Acme/commands       convert_manual (reference)       27   100%   100%     0
  Acme/guide          convert_manual (prose)            4   100%      -     1
Checker: 0 failing, 1 warning(s) (furniture)
Smoke test: passed
Index: replaced: ...
```

`pages` is the share of chunks that can cite a page, and `entity` the share of
a reference's chunks that name their command. `0 failing` and `Index:
replaced` mean the corpus is ready. Warnings do not stop a run; the corpus's
`STATUS.md` lists them. Messages during the run about Tesseract or RapidOCR
being missing are the optional step being skipped.

The command's exit status says the same: 0 when everything was converted, 2
when the index was built but some PDFs still wait, 1 when the run stopped
before replacing the index.

**When a PDF is held.** It stops instead of guessing. A PDF it cannot decide
about stays in `new_docs/`, listed in the report under "Still waiting in
new_docs/" with the reason:

| the report says | what to do |
|---|---|
| it has no title the PDF confirms | give the title |
| the document is mixed, or its shape is unclear | give `"shape"`: `"prose"` or `"reference"` |
| the command level is in doubt | give `"command_level"`: how deep in the PDF's bookmarks the entries sit, 1 for the top level |
| a second edition has no version | give `"version"`, as on the cover: `"2025.1"` |
| no text layer | the PDF is a scan. Run OCR on it with another tool first |
| no bookmark outline | the PDF has no bookmarks, so its structure cannot be checked. Convert it by hand (README, "The same, step by step") if you accept that |
| the release is already converted, or `docs/<slug>` exists | it is already in the corpus; take the PDF out of `new_docs/` |
| Docling is not installed | `pip install docling`, or give `"converter": "convert_manual"` |

Put the answers in a JSON file, keyed by the PDF's filename. A plain string is
a title; an object can hold any of `title`, `shape`, `command_level`,
`version`, `doc_id` and `converter`:

```json
{"guide.pdf": "Widget User Guide",
 "commands.pdf": {"title": "Widget Command Reference", "shape": "reference"}}
```

Save it anywhere outside the corpus and give its full path, then run the
update again:

```bash
python scripts/corpus.py update my-corpus -- --titles /path/to/titles.json
```

### Try a search

Before setting up an editor, ask the corpus something in the terminal:

```bash
python scripts/corpus.py search my-corpus "how do I reset the widget"
```

It prints what the assistant would get from a search: the best sections, each
with its document, breadcrumb and page. Search matches words, so a command
name or an error code on its own works best. `--limit 10` shows more.

### See where everything stands

```bash
python scripts/corpus.py list
```

| column | what it tells you |
|---|---|
| documents | how many converted documents the corpus holds |
| waiting | PDFs in `new_docs/` not converted yet: run `update` |
| index | `up to date`, or `STALE` when documents changed since it was built: run `update` |
| built with | the version of this repo that built the index, and `current`, `behind`, `ahead` or `differs` against your checkout |
| checks | failures and warnings from the checker, as last recorded; `--refresh` reruns them |
| served | whether an editor on this machine is set up to use it |
| last used | the last day the server logged a call, if its call log is switched on |
| path | where it is; `MISSING` means the folder moved or was deleted |

`list --html` writes the same table to `STATUS.html` in the corpora folder.
After that first time, every `corpus.py` command that changes something
rewrites the page. Builds run with the other scripts directly do not; run
`corpus.py list` to bring it up to date.

Each corpus also has its own `STATUS.md` at its root, with one row per document.

### Use it in an editor

```bash
python scripts/corpus.py install my-corpus
```

This sets the corpus's server up for GitHub Copilot in VS Code and Copilot
CLI, for every workspace. It needs nothing done first except a built index. It
makes a Python environment of its own in `~/.pdf-to-rag/`, checks that the
server answers, and adds one entry to `~/.copilot/mcp-config.json`. Start a
new chat in the editor afterwards. `corpus.py install my-corpus --uninstall`
takes the entry out.

For the Claude desktop app, Claude Code, Cursor or a shared server over HTTP,
see "What the MCP server does" in the README. The short of it: the corpus
folder holds a copy of `mcp_server.py` once `install` has run, and any client
that can start a stdio MCP server runs `python <corpus>/mcp_server.py`.

### A newer release of a manual arrives

Drop the new PDF in `new_docs/` and run the dry run. Search will answer from
the newest edition; older ones stay answerable when a question names their
version.

**Check the `doc_id` in the dry run.** Two PDFs are editions of one manual
only if they get the same `doc_id`, and that is taken from the filename with
its version removed. `guide.pdf` again, or `guide_2024.1.pdf` and
`guide_2025.1.pdf`, give `guide` both times, and the plan says "an edition of
a manual already here". `guide-old.pdf` and `guide-new.pdf` do not: the plan
says "a manual not converted here before", and running it would make a second
manual that also answers every search. Give the `doc_id` of the manual it
belongs to in the titles file:

```json
{"guide-new.pdf": {"doc_id": "guide"}}
```

`python scripts/editions.py status <corpus>` lists every manual with its
editions and marks the one search answers from.

**To keep answering from an older edition**, pin it. Make
`current_versions.json` in the collection folder (beside `new_docs/`), with
the manual's `doc_id` and the version to answer from:

```json
{"guide": "2024.1"}
```

Then run `corpus.py update <name>`, which rebuilds the index. Delete the line
and update again to go back to the newest.

### Removing a document

No command does this, so that nothing is lost by accident. By hand, in the
collection folder:

1. Delete the document's folder, `docs/<slug>/`.
2. Delete its PDF from `source/`, or move it out if you want to convert it
   again.
3. Run `python scripts/build_index.py <corpus>/<collection>` to rewrite the
   collection's catalog, then `python scripts/corpus.py update <name>` to
   rebuild the search index.

`corpus.py list` shows the index as `STALE` until the last step is done.

### Doing the steps one at a time

`update` runs about ten scripts in a fixed order. To run or redo one yourself,
the README's "The same, step by step" lists them. Two things to know there:
`--only` takes a document's slug (`guide-2025-1`, the folder name under
`docs/`), and after any step by hand the index must be rebuilt, which
`corpus.py update <name>` does.

### After pulling a new version of this repo

```bash
python scripts/corpus.py list
```

```bash
python scripts/corpus.py outdated
```

`list` shows which indexes were built by an older version (`behind`).
`outdated` lists the documents converted by an older version. An index is
brought up to date by `update`; a document only by reconverting it, which is
worth doing when the newer version fixed something that affects it.

### Moving or sharing a corpus

A corpus folder is self-contained: copy or sync the whole folder. On the other
machine, run `python scripts/corpus.py add <path>` to list it there. If you move
one on your own machine, `python scripts/corpus.py scan <folder>` finds it again.

## How versions are tracked

- The repo's version is the one line in the [VERSION](VERSION) file.
- Every converted document records the version and git commit that converted
  it, in its `manifest.json`.
- Every index records the version and commit that built it.
- Every corpus keeps a `corpus.json` at its root: an id, what created it, and a
  history of each conversion and index build with the version that ran.

Documents and indexes made before this was added show as "not recorded".

When you change the scripts in a way that changes what a conversion or an index
produces, raise the number in `VERSION`. That is what lets `outdated` tell old
documents from new ones.

## Where things live

| place | holds |
|---|---|
| this repo | the scripts. No data. |
| `~/pdf-to-rag/corpora/` | corpora made with `corpus.py new`, and `STATUS.html`. `PDF_TO_RAG_CORPORA` names another folder. |
| `<corpus>/corpus.json` | what the corpus says about itself |
| `<corpus>/STATUS.md` | the corpus's own status page |
| `<corpus>/mcp-index.sqlite3` | the search index |
| `<corpus>/<collection>/new_docs/` | PDFs waiting |
| `<corpus>/<collection>/source/` | PDFs already converted |
| `<corpus>/<collection>/docs/<slug>/` | one converted document |
| `<corpus>/<collection>/current_versions.json` | pins, if you made any |
| `<corpus>/<collection>/.rebuild-backup/` | where a converter builds a document before moving it into place. Leave it. |
| `<corpus>/mcp_server.py`, `<corpus>/.vscode/mcp.json` | the server's copy and an editor config, written by `install` or `--emit-vscode-config`. Do not edit the copy. |
| `~/.pdf-to-rag/corpora.json` | the registry: where your corpora are. Safe to delete; `scan` rebuilds it. `PDF_TO_RAG_REGISTRY` names another file, or `off`. |
| `~/.pdf-to-rag/env-*/` | the Python environment the editor runs the server in |

## When something looks wrong

| you see | do |
|---|---|
| `STALE` in the index column | `corpus.py update <name>` |
| a number under `waiting` | `corpus.py update <name>`; if PDFs still wait, the report says what each needs |
| `MISSING` | the folder moved: `corpus.py scan <where it is>`. It was deleted: `corpus.py forget <name>` |
| `behind` under built with | `corpus.py update <name>` rebuilds the index when documents changed; `corpus.py outdated` shows which documents are old |
| failing checks | open the corpus's `STATUS.md`, section "Health", for which document and why |
| a corpus you built is not listed | `corpus.py add <path>` |
| `names 2 corpora; give the path of one` | two corpora share a name: use the path in place of the name |
| `No collection under ...` | no PDF is in a `new_docs/` folder yet: copy them into `<corpus>/<collection>/new_docs/` |
| `titles.json is not readable JSON` | the path is wrong (give the full path) or the file is not valid JSON |
| `search` finds nothing | use fewer words, or a command name or error code on its own |
| two manuals where there should be two editions of one | remove the extra document ("Removing a document"), then add its PDF again with a `doc_id` ("A newer release of a manual arrives") |
| the assistant does not see the corpus | `corpus.py install <name>`, then start a new editor session |

## Asking an agent to do it

The repo is also a Claude skill. Point an agent at it and say what you want in
plain words: "make a corpus called acme from the PDFs in this folder", "update
all my corpora", "which of my corpora need rebuilding". The agent runs
`corpus.py list` first, so it does not need to ask you for paths.

## What it does not do

- It does not delete a corpus or a converted document. Deleting is yours to do.
- Search matches words, not meaning. A question in words the manuals never use
  can miss.
- It reads PDFs with a text layer. Scanned PDFs need OCR first, and HTML help
  folders are not read.
- Conversion, the index and the server run on your machine, with no API key
  and no network once installed. The one exception is `eval_answers.py`, which
  sends questions to Claude to grade the answers.
