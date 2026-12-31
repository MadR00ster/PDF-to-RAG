# Runbook: build or update a corpus

The routine job as fixed steps, for an agent that should follow rather than
decide: a smaller model, or any model on a task with nothing unusual in it.
Each step is a command, what to look at, and what to do next. Where a step says
**ask**, stop and ask the user; do not choose for them. `SKILL.md` has the
reasons and everything this leaves out.

Run every command from the repo's root. `<name>` is the corpus's name.

## Rules

- Run only the commands written here. Do not run a converter, `enrich_chunks.py`
  or `build_search_db.py` yourself.
- Never delete, move or edit anything under a corpus folder, apart from copying
  PDFs into `new_docs/`.
- Never invent a title, a version or a document shape. Those come from the user.
- If a command prints something this runbook does not cover, stop and show the
  user the output.

## Steps

**1. Requirements, once per machine.**

```bash
pip install -r scripts/requirements.txt
```

Needs Python 3.11 or later. If it fails, stop and show the error.

**2. Find the corpus.**

```bash
python scripts/corpus.py list
```

- The corpus is listed: use its name. Go to step 3.
- The user wants a new one: **ask** for a name and a collection name (the
  vendor or product) if they gave none, then run the next command and go to
  step 3.
- Its path column says `MISSING`: **ask** where the folder is now.

```bash
python scripts/corpus.py new <name> --collection <collection>
```

**3. Put the PDFs in place.** Copy (do not move) the user's PDFs into the
`new_docs` folder that `new` printed, or `<path>/<collection>/new_docs/` for a
corpus that exists. Only `.pdf` files. If the user gave something else (HTML,
Word files, a folder tree of mixed files), stop and tell them.

**4. Read the plan.**

```bash
python scripts/corpus.py update <name> -- --dry-run
```

It changes nothing. For each waiting PDF it prints `shape:`, `title:`,
`version:` and `doc_id:` lines.

- It says `No collection under ...`: no PDF is in a `new_docs` folder. Go back
  to step 3.
- Show the user each PDF's `title:` line and **ask** whether any is wrong. A
  title read from the PDF can be a product name or a first heading.
- A PDF has a `WAITS:` line: it will be held. Collect what the line asks for
  now, as in step 6, and pass `--titles` in step 5.
- The user said a PDF is a newer release of a manual already in the corpus,
  but its `doc_id:` line says `a manual not converted here before`: stop and
  show the user. It needs a `doc_id` in the titles file, which is their call.

**5. Build.**

```bash
python scripts/corpus.py update <name>
```

This can take minutes per large PDF. Let it finish. Then act on its exit
status and the report between the two lines of `=`:

| exit status | meaning | do |
|---|---|---|
| 0 | every PDF converted, index replaced | step 7 |
| 2 | some PDFs converted, some held under "Still waiting in new_docs/" | step 6 |
| 1 | it stopped; the report has a `STOPPED:` line | show the user that line and the `FAIL` lines above it, and stop |

**6. Held PDFs.** Each held PDF has reason lines under its name. Show them to
the user word for word and **ask** for what they name: usually the manual's
title, sometimes whether it is prose or a reference, or its version. A PDF
with no text layer is a scan: tell the user it needs OCR first, and leave it.

Write the answers to a file `titles.json` outside the repo, keyed by the PDF's
filename:

```json
{"guide.pdf": "Widget User Guide",
 "commands.pdf": {"title": "Widget Command Reference", "shape": "reference"}}
```

Allowed keys in an object: `title`, `shape` (`prose` or `reference`),
`command_level` (a number), `version`, `doc_id`, `converter`. Then:

```bash
python scripts/corpus.py update <name> -- --titles <path>/titles.json
```

Go back to the table in step 5. If the same PDF is held twice for the same
reason, stop and show the user.

**7. Confirm.**

```bash
python scripts/corpus.py status <name>
```

Check three lines: `documents:` ends with `0 PDF(s) waiting` (or only PDFs the
user chose to leave), `index:` says `up to date`, and `checks:` says
`0 failing`. If one is off, show the user; do not try to repair it.

Then ask the index one thing a new document should answer, using a word from
one of its titles:

```bash
python scripts/corpus.py search <name> "<a word or two>"
```

It should print `1 result(s)` or more, naming that document. `No matches`
for a word that is in a title: show the user.

**8. Connect an editor, if the user wants it.** For GitHub Copilot in VS Code
or Copilot CLI:

```bash
python scripts/corpus.py install <name>
```

It changes the user's Copilot configuration, so run it only when asked. For
another client, tell the user to register `python <corpus path>/mcp_server.py`
as a stdio MCP server; do not edit their configuration files yourself.

## Report

End with these, taken from the output and not from memory:

- the corpus's name and path;
- the table from the update report (document, converter, chunks, pages,
  entity, warnings);
- the checker's line, the smoke test's line and the index's line;
- each PDF still waiting, with its reason;
- whether an editor was connected.

## Hand the task back when

- the input is not a folder of PDFs, or the corpus was made by something else;
- a check fails or the run stops;
- the user wants anything not above: pinning an older release, comparing
  editions, measuring search, repairing a document, serving over HTTP.

Those need `SKILL.md` and judgment.
