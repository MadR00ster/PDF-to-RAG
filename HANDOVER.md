# Hand-over: working on this repo

For whoever changes this code next. `SKILL.md` and `references/` say what the
pipeline does and why; this file says how the code is laid out, how to work on
it, what bit earlier sessions, and what is still open.

## Where things stand

Updated 2026-12-24.

- **Scope (the user, 2026-12-01): the job is this repo, and the live corpus
  is the only corpus.** The work copies that used to sit beside it were
  deleted on 2026-12-01. The corpus is a personal project and may be rebuilt
  from its PDFs when that is worth doing (the user said "it's fine to rebuild
  the corpus completely"); this repo's code is still the job, and a corpus is a
  place to measure it on. Changing the live corpus still needs the user's
  go-ahead.
- `main` has every merged pull request up to #28. #22 (`older-editions`)
  merged on 2026-11-12; #23 (`docling-decision`: `outline()` shared in
  `_common.py` so `convert_docling.py` collapses U+2028 too, test 11g; the
  Docling against prose-path measurement; SKILL.md's prose routing decided for
  `convert_manual.py`) on 2026-11-30.
- #24 (`prose-default`) was opened with `docling-decision` as its base and
  merged there, not into `main`; #25 carried the same two commits to `main`:
  the code follows the prose decision. `update_corpus.py` converts prose with
  `convert_manual.py` whether or not Docling is installed (`convert_docling.py`
  only where `--titles`, `--prose-converter` or the manual's other editions
  name it, and a hold where Docling is missing); `pick_extractor.py` names
  `convert_manual.py --shape prose` and then `enrich_chunks.py`, with
  `convert_docling.py` as the fallback; test 53n.
- #26 (`corpus-status`): `scripts/corpus_status.py` and `STATUS.md` (design and
  decisions below), the `code_commit` key in the index's `meta` table, and
  `editions.layout_problem`, the corpus-root refusal `update_corpus.py` and
  `corpus_status.py` share. Tests 62–62l.
- #27 (`known-issues-small`): STATUS.md says an index is stale by
  `update_corpus.py`'s own comparison and describes the index that was served or
  built; the HTTP server closes the index connection each request thread
  opens; a test for `ocr_figures.py` without Tesseract's language data;
  `eval_answers.py` keeps the user's Claude Code configuration out of a run by
  default and has `--jobs`; an HTTP call-log line carries the client name its
  token gave.
- #28 (`older-edition-fixes`): a heading the text layer garbled still starts
  its entry in a command reference, and older editions' page furniture (page
  labels, running headers) is stripped like the current edition's.
- **Full rebuild, 2026-12-01: tried, not swapped in.** The live corpus was
  reconverted from its 34 PDFs with this code and compared with the live
  index. It lost 4 questions at hit@5 (136 to 132 of 146; MRR 0.820 to 0.813),
  so the live corpus keeps its existing conversions, with an index built by
  today's `build_search_db.py` (74/90/93, MRR 0.820, unchanged). See
  `references/retrieval-measurement.md`, "Full rebuild (2026-12-01)", and the
  last item under "Known issues".
- **Pages in place on the live corpus, 2026-12-14 (the user's go-ahead).**
  `backfill_pages.py` gave the 23 documents that had no pages their page
  numbers, and their figures were extracted again, so all 34 documents now
  cite pages. Nothing was reconverted: no body, heading or file name changed.
  **The baseline to compare with is now 73/90/93, MRR 0.817** (one figure
  question, f15, went from rank 1 to 2; the other 145 kept their rank). See
  `references/retrieval-measurement.md`, "Pages in place on the live corpus
  (2026-12-14)".
- `main` has every merged pull request up to #32 (#29 the rebuild record, #30
  the call log's lock, #31 documents described by kind instead of by name, #32
  the finished dataset-quality plan removed).
- **Corpus management, 2026-12-24 (branch `claude/exciting-tesla-k01oin`, not
  merged).** Asked for by the user: corpora live outside the checkout, and
  nothing said which corpora existed or which release built each. Added: a
  `VERSION` file (0.1.0) stamped into every manifest and index;
  `corpus.json` at each corpus root; a per-user registry; `scripts/corpus.py`
  (`new`, `list`, `status`, `update`, `outdated`, `install`, `add`, `scan`,
  `forget`); and `GUIDE.md`, the page for people. The user's decisions: no
  datasets and no registry inside the checkout; no command that deletes a
  corpus; no background service (the HTML page is static, rewritten by
  `corpus.py` commands). Design in "Structure" below. Not done: builds run
  outside `corpus.py` do not rewrite `STATUS.html`; `list` assumes the index
  is `<root>/mcp-index.sqlite3`; no git tag was made for 0.1.0.
- Compare branches with `origin/main` after `git fetch`, not with a local
  `main`: a stale local `main` is how this section once listed a merged branch
  as unmerged.

### Next, in order

1. ~~Land `docling-decision`.~~ Merged as #23.
2. ~~Make the code follow the prose decision.~~ Done in #25.
   `convert_manual` is the default prose converter in `update_corpus.py` and
   `pick_extractor.py`; `--prose-converter convert_docling` stays as the
   fallback for a document whose prose path fails `check_corpus.py --strict`.
   Decided 2026-11-30 by the planner under the user's standing instruction;
   measurement: `references/retrieval-measurement.md`, "Docling against the
   prose path".
3. ~~`STATUS.md` in the corpus output folder.~~ Done in #26 (asked by the
   user 2026-11-28; what was built is below).
4. ~~The `--ident-index` decision.~~ Kept off, by the user, 2026-11-30 (under
   "Open work").
5. **Nothing more in the repo until there are real questions.** The planner's
   recommendation of 2026-12-14: the last measured
   changes each moved one or two questions of 146, and every one of those
   questions was written by someone who had just read the answer. The call
   log (`PDF_TO_RAG_LOG`) had recorded no call by 2026-12-20. After a few
   weeks of use, `triage_log.py` turns the log into `real` questions; score
   them, and work on what they miss. Other reasons to come back: a document
   that fails to convert, or a second user who needs access (`ROADMAP.md`).

### `STATUS.md` for a corpus (built on `corpus-status`)

A generated, human-readable page at the corpus root (next to
`mcp-index.sqlite3`) saying what the corpus holds and whether it is healthy, so
someone opening the folder on another host, or a teammate, needs no tools to
know its state. Asked for by the user 2026-11-28; the open questions were
settled by the planner under the user's standing instruction.

- **Writer:** `scripts/corpus_status.py <corpus> [--eval-result FILE] [--pdf]`,
  standard library plus `editions.py` and `_common.py`. It writes only
  `<root>/STATUS.md`, through a temp file in the same folder and `os.replace`,
  and refuses a path that is one collection of a corpus (the rule is
  `editions.layout_problem`, shared with `update_corpus.py`; tests 53g, 62k).
- **Content**, all derived: the header ("Generated by scripts/corpus_status.py
  at <UTC>. Do not edit; it is rewritten." and the scripts commit); per
  collection one row per document (slug, title, version, current or
  superseded, converter, chunks, share with pages, figures and how many
  unattached, check status); pending work (`new_docs/`, `superseded.json`
  entries not converted, PDFs no document accounts for, by the rules of
  `editions.py` and `check_corpus.py`); the index from its `meta` table and
  `documents` table, **stale** by `editions.changes_since_index`, the comparison
  `update_corpus.py` converts by (each document's `manifest.json` and
  `figures.json` and each collection's `current_versions.json`, by content, from
  the index's `sources` table; test 62n), or when a document is on disk and not
  in the index or the reverse; health, which is
  `check_corpus.py`'s findings by type and per document (`--no-pdf` unless
  `--pdf`). The checker is run as a subprocess with `--json` to a temp file: it
  has only a command line, and must import nothing from `scripts/`.
- **Rules:** relative paths only (the `meta` `root` value is never printed, and
  the page is scrubbed of the corpus's own path); everything sorted, so two
  runs on an unchanged corpus render the same text apart from the "Generated"
  line (test 62e). **A run that changes nothing writes nothing:** if the file
  exists and its text equals the new text apart from that line, it is left
  untouched, mtime included, since the corpus syncs over a cloud folder and test 53
  pins that a no-op run touches no file (test 62l).
- **Writers:** `update_corpus.py` runs it last in every run that is not
  `--dry-run`, including one that holds PDFs or stops, and a failure of the
  step is a note in the report, not a change of exit status.
  `build_search_db.py` runs it after writing the index the corpus serves,
  decided by `copy_serves(root, out_path)`, the same test as for the server
  copy; `--no-status` skips it. Both pass the index they served or built as
  `--db`, so the page describes that file: named relative to the corpus root,
  or "outside the corpus" with no path (test 62m). `index meta` gained one key, `code_commit`
  (the short commit of the scripts' checkout, "" without git).
- **Decisions, and why:**
  - (a) One `STATUS.md` at the corpus root only. Each collection already has
    `docs/README.md`, written by `build_index.py`; a second per-collection page
    would be two places to read and keep in step.
  - (b) No eval scores unless `--eval-result` names an `eval_search.py --json`
    file. A score goes stale the moment the corpus changes and depends on the
    question set, so a page that showed one unasked would say something false
    without anyone having changed it.
  - (c) Both `update_corpus.py` and `build_search_db.py` refresh it: whichever
    command last changed the served index. Never a scratch build or
    `update_corpus.py`'s candidate: that is the server-copy lesson under
    "Things learned the hard way" again, and the page would describe an index
    nobody serves.
- The October 2026 review (`IMPROVEMENT.md`) and the plan that carried it out
  (`TODO.md`, tasks T01–T26) are finished and were deleted on 2026-11-09. Read
  them in git history at `935af75`. What they left open is under "Open work"
  below; T23 (one `collection.json` per collection) was decided against, and
  its design is in that history for when a fourth per-collection setting makes
  it worth it.
- `ROADMAP.md` is the shared answering server. Its HTTP transport is built;
  the rest waits on the user.

## How to work

1. One change, one commit (or a few small ones). The full suite passes before
   each commit, and `python tests/run_each.py` passes before a push that adds
   tests. The suite takes about 8 minutes serially; `python tests/run_parallel.py`
   runs the test files two at a time (about 7 minutes on a 32-core Windows
   machine, slower than serial on a 2-core CI runner; its docstring has the
   numbers).
2. Work on a branch and open a pull request against `main`. CI runs Linux and
   Windows, Python 3.11 and 3.13, on every push and weekly. A red cell, Windows included, is yours to fix.
   Every pull request's base is `main`, even when its branch starts from one
   not merged yet: say "stacked on #N" in the description instead. A pull
   request based on another branch merges into that branch (#24 did).
3. A bug fix comes with a test that fails without it. Show that it fails:
   stash `scripts/` (`git stash push -- scripts`), run the new test, pop.
4. Never write a measurement you did not take. Steps that need the user's
   corpus go under "Measurements owed" below.
5. Put no model names in commits, code or docs.
6. The live corpus runs this repo's server and scripts, never
   bespoke copies. Changing it needs the user's go-ahead.

## Structure

- `scripts/_common.py` holds what several scripts share, standard library only:
  `pick_command_level`, `detect_shape`, `looks_like_entry`, `slugify`,
  `strip_emphasis`, `BREADCRUMB_SEP`, `utf8_console`.
- **Rules that exist twice on purpose.** `check_corpus.py` and `mcp_server.py`
  import nothing from `scripts/`: the checker so a converter bug cannot pass
  itself, the server so it is one file that ships beside its index. (The MCP SDK
  is its one requirement, and `--install` fetches it.) Each copy of a rule is held to the shared one by a test:
  - the skip rule: `editions.skips_name`, `check_corpus.index_skips` and the
    server's (test_31b)
  - the collection key: `build_search_db.slugify` and
    `check_corpus.collection_key` (test_35c)
  - the version rule (test_20b), and the rest in test_37, test_47 and test_50.
- **Documents are (collection, slug).** `Corpus.document(collection, slug)`,
  `document_label`, `section_figures` and `entry_lines` all take both, and
  `search()` raises if given a `document` without its `collection`. A query
  added to `mcp_server.py` that narrows by slug must narrow by collection too.
- **The folder name is the slug.** `build_search_db.load_documents` sets
  `manifest["slug"]` from it and warns when the manifest's copy differs. Walk
  `docs/` with `editions.document_dirs(docs)`, never
  `glob("*/manifest.json")`.
- **Converters write to staging.** All three build in
  `editions.staging_dir(out_root, slug)`, then call
  `editions.publish(staging, out_dir)`, then `editions.finish(plan)`. New
  converter code follows the same order and never writes into `out_dir`.
- `convert_manual.py` is both pymupdf4llm converters: `convert` (prose) and
  `convert_reference`, chosen by `--shape`. `rebuild_reference.py` is a thin
  wrapper that keeps its command line. Both read pages with `page_markdown`,
  strip furniture with `join_pages`, cut with `chunk_spans` and read a chunk's
  pages with `trim_span` and `page_range`: a chunk is on the page its first
  word is, not the one its leading newline is on.
- `backfill_pages.py` gives a document converted without pages its `page_start` and
  `page_end` from the PDF's text, writing only the manifest (backup first). A
  chunk too short to match takes its next neighbour's page and carries
  `pages_from: neighbour`; `check_corpus.py` does not hold that page to the
  outline (test_18b).
- Every manifest carries `schema_version` and `converter`
  (`scripts/manifest.schema.json`); no converter writes `chars`.
- **Provenance is `scripts/provenance.py`**, standard library only. The stamp
  (`code_version` from the `VERSION` file, `code_commit`, `code_dirty`) goes
  into `converter` through `editions.converter_record` and into the index's
  meta in `build_search_db.build`. `corpus.json` gets a line from
  `editions.finish` (a conversion, only where the collection or the folder
  above it already has a record: a first conversion cannot tell which of the
  two is the root), from `build_search_db.main` (a build `copy_serves` says is
  the served index, the test STATUS.md uses; this one creates the record) and
  from `update_corpus.build_and_swap` after the swap (the candidate's own build
  records nothing). `corpus_status.py`, a dry run and a run that changes
  nothing never write it: a corpus syncs over cloud storage. A record or
  registry that cannot be read is never replaced, and never fails a build.
- **Raise `VERSION` with any change to what a conversion or an index holds.**
  `corpus.py outdated` compares manifests with it; a change that leaves it
  alone is invisible there.
- `scripts/corpus.py` is the registry's command line. `inspect` reads a corpus
  with `corpus_status.gather`, `read_index` and `compare_index`, so "stale"
  there is `update_corpus.py`'s own comparison; the checker's counts are read
  from STATUS.md, not rerun. What follows a bare `--` is cut off before
  argparse and passed to the script the command runs.
- `editions.collections_under(path)` is how every command line turns a path
  into collections, and `editions.find_collections` is the one rule for what a
  collection is.
- The search experiments (`--body-without-breadcrumb`, `--ident-index`) are
  flags, off. Changing a default is the user's decision, on measurements.

## Tests

- `tests/_support.py` has the fixture writers and `WS`, a per-process
  workspace. It builds `corpus()`, `index()`, `fig_corpus()`, `hand_corpus()`
  and `gadgets()` the first time a test asks for them.
- Read what `WS` gives you; never change it. To change something, copy it
  first with `WS.fresh(src, name)`. For a new collection holding fixture
  PDFs, use `WS.collection(name, "prose", "ref", ...)`.
- A test that checks a step runs that step itself, in its own folder.
- New tests go in the file for their area: `test_converters.py`,
  `test_server.py`, `test_figures.py`, `test_checker.py`, `test_editions.py`,
  `test_update.py`, `test_usage.py` (the call log's triage and answer
  grading), `test_backfill.py`, `test_check_script.py`, `test_http.py`,
  `test_status.py` (`corpus_status.py` and the two commands that refresh it) or
  `test_corpus.py` (`provenance.py` and `corpus.py`; its `Machine` gives a test
  a registry, a corpora folder and an editor config of its own).
- `_support.py` points `PDF_TO_RAG_REGISTRY` and `PDF_TO_RAG_CORPORA` at a
  temporary folder for the whole process, so no test writes to the home folder
  of whoever runs it. A test that starts a script with an `env` of its own
  must carry those two along.
- **Test numbers.** Each test's number is unique across files; pick the next
  free one in the area's range and keep its letter series together: 53–53n
  `update_corpus.py` (53h, on `editions.waiting_collections`, is in
  `test_editions.py`); 54–54c the server's call log; 55–55c `triage_log.py`;
  56–56e `eval_answers.py`; 57–58f `check_script`; 59–59l the HTTP transport;
  60–60l `get_section`'s passages and `eval_search.py --cost`; 61–61h
  `backfill_pages.py` (18b, the checker's side of its flag, is in `test_checker.py`);
  62–62n `corpus_status.py`, STATUS.md and the `code_commit` meta key;
  63–63s `provenance.py` and `corpus.py`.
  22d is the server copy only the index it serves may refresh; 22e is the
  editor entry keeping its `env` across a rebuild; 25g is
  `editions.publish` putting the old document back.
- test_53i reads the bash blocks under README's "The same, step by step" and
  SKILL.md's "Adding one document later": a step named there that
  `update_corpus.py` does not run fails it.

## Things learned the hard way

- **A build rewrites the server copy at the corpus root.** Scoring a candidate
  with `build_search_db.py --root <live corpus> --out <scratch>` used to
  replace the live `mcp_server.py` while the live index stayed old. "Inside
  the corpus" was not enough either: `update_corpus.py`'s candidate sits beside
  the live index, so the copy was new for the whole smoke test and eval, and
  stayed new if the run was interrupted. Now only a build of the index the copy
  serves refreshes it (`build_search_db.copy_serves`: the default index, or the
  one `.vscode/mcp.json` opens with the copy; test_22d), or
  `--emit-vscode-config` asks for it; `update_corpus.py` refreshes it after the
  swap. STATUS.md follows the same rule (`build_search_db.write_status`, under
  the same `copy_serves` test; test 62i). Without `--out`, the build still replaces the live index;
  `update_corpus.py` is the gated way to do that.
- **`editions.publish` is two renames.** Between them `docs/<slug>/` does not
  exist; if the second fails (Windows, a file held open), the old document is
  renamed back before the error is raised (test_25g).
- **Windows.** CI is the only Windows machine. Folder names with a trailing
  space are invalid there. Names differing only in case are one folder.
  `tempfile` paths come back in 8.3 short form (`RUNNER~1`), so compare paths
  with `os.path.realpath`, never as text.
- **Editing with a script.** When a scripted edit replaces text, assert that
  each `old` string matches exactly once. If you rerun such a script, guard
  against replacements whose new text contains the old: one edit went in twice
  that way, caught by reading the diff.
- **Prove "nothing else changed" with a diff.** Convert every fixture PDF
  with the code before and after (`git stash push -- scripts` to get the old
  code) and `diff -r` the `docs/` trees.
- **pymupdf4llm's whole-document markdown** is its page-chunked markdown
  joined. That holds by construction in 1.28.2; the prose converter relies on
  it and a test pins it.

## Open work

### Measurements owed

Each needs the user's corpus or an optional tool, so none was taken. Never
fill one in with a number you did not measure.

| change | what to measure | how |
|---|---|---|
| Short lines that begin the title are kept | Lines no longer deleted as furniture | `enrich_chunks.py <collection> --dry-run --list-furniture` with `TITLE_SHARE = 0` (the old rule) and with 0.6, diffed; for references, reconvert one and run `check_corpus.py` |
| Reference breadcrumbs from the TOC chain | Search change | `eval_search.py --json` before and after reconverting the references, `--compare` |
| `eval_answers.py`'s isolation from the user's configuration | Whether `--setting-sources ""` and `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1` keep a user-level CLAUDE.md, and plugins, out of a run. Hooks and auto-memory were checked (the script's docstring says how); the login on the machine it was written on had expired, so no run could show what the model saw | Put a CLAUDE.md with a marker word in `~/.claude/` and ask one question that would reveal it: `eval_answers.py --limit 1`, with and without `--use-my-config` |
| `mcp_server.py --install` | Whether Copilot in VS Code lists and calls the tools from the entry it writes, on Windows too. The entry follows VS Code's documentation of 2026-12-15, and the tests start the server through it with the SDK's client, not from VS Code | `--install` on a machine with VS Code and Copilot, then ask something the corpus answers |
| README's "Connecting a corpus to Claude chat" | Whether claude.ai accepts `mcp_server.py --http` with an `Authorization` request header and completes the handshake; whether the desktop-app entry lists the tools. Both were written from Anthropic's docs, not tried | Needs a public HTTPS URL and an organization that has request headers (beta); for the desktop app, a Windows machine with Claude installed |

`--ident-index` stays off (the user, 2026-11-30). Measured 2026-11-12 it
moved one question of 146 (q74, 2 to 1), and the 2026-11-28 measurement showed
that one or two rank changes happen from adding chunks alone. Measure it again
when there are `real` questions, asked by someone who had not read the answer.

The prose routing is decided (2026-11-28): `convert_manual.py --shape prose`
and `enrich_chunks.py` are the default, `convert_docling.py` a fallback for a
document the prose path fails on. The measurement is in
`references/retrieval-measurement.md`, "Docling against the prose path". The
documents and, on `prose-default`, the code follow it. `pick_extractor.py`'s
anchoring and fallback bands were fitted to Docling's output and are printed
under the fallback only; the light path has no such bands, and none was
measured.

### Known issues

Noticed, not fixed. Fix one with a test, and delete its line here.

- **Pending the user's decision, not a bug to fix:** the index shifts the BM25
  scores of current editions by adding the chunks of older ones (measured when
  ten older editions were converted: 8 of 146 questions changed rank, none to
  an older edition; `references/retrieval-measurement.md`, "The ten older
  editions"). Fixing it changes search results for every index that holds more
  than one edition, so it waits for the user. The idea: keep non-current
  editions out of the collection statistics (document frequency and average
  length), so the current editions score as they would without the older ones;
  older editions stay searchable when a call names them. Measure with
  `eval_search.py --compare` before and after.
- The reference converter's fallback can still take a later running header as
  an entry's start: where an entry's heading is on its bookmark's page neither
  exactly nor nearly, `convert_manual.convert_reference` takes the first line
  that is exactly the title up to 40,000 characters on, as it always did. Kept
  (the planner, 2026-12-01): dropping it changes owners in existing indexes and
  nothing measured it.
- "Note - Viewing PDF files within a browser causes some links not to
  work. Use the online version for full navigation." is on every page of one vendor's
  manuals (2022.4 and the current ones) and is kept in their chunks: the
  furniture pass drops a repeated line only when it is the title, "Feedback", a
  page label or a running header.
- **The current prose chunker cuts some prose documents and the largest
  command reference coarser than the chunker that made the live conversions**
  (an earlier version of it): the same PDFs give 2 to 4 times fewer chunks (a
  1,024-page prose guide 1,161 to 393, a 780-page one 765 to 269, a 498-page
  one 518 to 128; the 6,414-page reference 4,511 to 2,338; 26,491 chunks to
  20,368 over the 34 documents). A full reconversion with current code
  therefore loses 4 questions at hit@5 (2026-12-01;
  `references/retrieval-measurement.md`, "Full rebuild (2026-12-01)"). A finer
  cut, measured, is needed before the live corpus is reconverted; until then
  it keeps its old conversions with an index built by current code.
