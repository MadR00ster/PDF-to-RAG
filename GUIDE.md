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
| document | one converted PDF. Two releases of the same manual are two documents, called editions. |
| chunk | one piece of a document, a few kilobytes, with its breadcrumb and page range. Search returns chunks. |
| index | `mcp-index.sqlite3` at the corpus root: the search index the server reads. |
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
| find documents converted by an older version of this repo | `python scripts/corpus.py outdated` |
| use a corpus from VS Code or Copilot CLI | `python scripts/corpus.py install <name>` |
| register a corpus built before, or on another machine | `python scripts/corpus.py add <path>` |
| find corpora after moving folders around | `python scripts/corpus.py scan <folder>` |
| take a corpus off the list (deletes nothing) | `python scripts/corpus.py forget <name>` |
| check a corpus for problems | `python scripts/check_corpus.py <corpus>` |
| see which releases of each manual a corpus holds | `python scripts/editions.py status <corpus>` |
| measure how well search answers a set of questions | `python scripts/eval_search.py` (see README) |
| export every chunk for another system | `python scripts/export_chunks.py --root <corpus> --out chunks.jsonl` |

Once a corpus is installed in an editor, the assistant gets ten tools: search,
read a section, look up one command or error code, explain a tool log, check a
script against the reference, list documents, show a table of contents, compare
two releases of a manual, and fetch a figure or a page as an image.

## Day to day

### Once per machine

Python 3.11 or later, then:

```bash
pip install -r scripts/requirements.txt
```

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

The first prints the plan. The second converts every waiting PDF, checks the
result, builds a new index and swaps it in only if it passes a smoke test. Run
it again whenever new PDFs arrive.

It stops instead of guessing. A PDF it cannot decide about stays in
`new_docs/`, and the report says what it needs, most often a title. Put the
answers in a JSON file and pass it on:

```json
{"guide.pdf": "Widget User Guide"}
```

```bash
python scripts/corpus.py update my-corpus -- --titles titles.json
```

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
CLI. For the Claude desktop app, Claude Code or a shared server over HTTP, see
"What the MCP server does" in the README.

### A newer release of a manual arrives

Drop the new PDF in `new_docs/` and run `update`. Search then answers from the
newest release; older ones stay answerable when a question names their version.
To keep answering from an older release, pin it (README, "The same, step by
step").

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
