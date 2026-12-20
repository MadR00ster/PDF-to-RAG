# Retrieval measurement on a real corpus

Measured, not assumed: the test set, the method, the numbers and the decisions
they drove, on one corpus — 24 manuals from two vendors, 23,856
pages, 14,860 sections. The method transfers; the numbers are this corpus's.
Reproduce them with `scripts/eval_search.py` against the corpus's
`eval/questions.jsonl`.

## The test set

57 text questions, one per section drawn by `sample_sections.py --n 60 --seed 7`
(two of the 59 skipped: a copyright page and a contents stub), each written
while reading its answer:

| kind | n | what it tests |
|---|---|---|
| identifier | 26 | names a command, option, rule or message |
| concept | 20 | natural wording, sharing some of the section's terms |
| paraphrase | 11 | deliberately avoids the section's own terms |

19 figure questions — 10 from one vendor's manuals, 9 from the other's — come from
`sample_sections.py --figures` (seeds 11 and 13), each written after looking at
the figure. Five are answerable only from words inside a raster image: step
names in a flowchart, signal names in a waveform, column names in a table.

Three misses turned out to be right answers the test did not list. One
question's answer was a command's EXAMPLES chunk, and the DESCRIPTION chunk
search returned explains the same option; another named no tool, and search
returned the other vendor's section on the same behaviour; a figure question's
flow is also spelled out, step by step, in the companion reference manual. Each
was added as an answer, with a note saying so. Review misses before believing
them.

## Whole-corpus baseline (2026-11-12)

The 76 questions above were drawn when the corpus had 24 manuals. The live
corpus now has 34 documents (26,491 chunks), and ten of them, 12,364 chunks,
had no question: the eight manuals of one tool family (a command reference, a
message reference, a variable-and-attribute reference, a 4-chunk invocation
page, a library tool's command reference, and three user guides of 173, 779 and
1,413 pages) and two older editions of one prose guide. The set now has 146
questions, over a copy of the live corpus's index (`mcp-index.sqlite3`, built
2026-11-10, code `1fa341f`).

What changed in the set:

- Every answer of the 76 also carries a `quote` form (`doc_id`, `version`, a
  short phrase that is in that section and no other of its document). Scored
  with the file form, the quote form, or both, the 76 give the same rank on
  every question (`eval_search.py --compare`: 0 rank changes).
- 70 new questions, written with the answer section open and carrying `quote`
  answers only: 43 for the eight manuals of the tool family (5 or 6 each, 3 for
  the invocation page, whose whole text is 4 chunks), 4 figure questions
  (2 each for two of the three user guides), 15 top-ups so that every current
  document has at least 3, and 8 `version` questions for the prose guide that
  has three editions. Of the large chunks (the three user guides: 8,000 to
  9,000 characters each) the question author read the opening of each section,
  not all of it, and wrote each question from what was read.
- A `version` question carries `document` and `version`, and `eval_search.py`
  searches that edition only, as `search_docs` does. Before this change every
  question was a plain search, which answers from the edition in use, so a
  question about an older edition could only score as a miss. The 8 `version`
  questions (2022.4, 2025.2 and 2026.2 asked the same two questions, and the
  last two asked of 2025.2 and 2026.2 alone) all rank first: a scoped search
  of one edition tests the scoping, not ranking across editions, so that 100%
  says little about retrieval.

Scores, through the shipped defaults:

| set | kind | n | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|---|---|
| old 76 | identifier | 26 | 81% | 100% | 100% | 0.897 |
| | concept | 20 | 70% | 90% | 90% | 0.800 |
| | paraphrase | 11 | 45% | 64% | 73% | 0.538 |
| | figure | 19 | 63% | 89% | 95% | 0.774 |
| | all | 76 | 68% | 89% | 92% | 0.789 |
| new 70 | identifier | 22 | 91% | 100% | 100% | 0.947 |
| | concept | 25 | 76% | 88% | 100% | 0.835 |
| | paraphrase | 11 | 64% | 73% | 73% | 0.692 |
| | figure | 4 | 50% | 75% | 75% | 0.625 |
| | version | 8 | 100% | 100% | 100% | 1.000 |
| | all | 70 | 80% | 90% | 94% | 0.854 |
| all 146 | identifier | 48 | 85% | 100% | 100% | 0.920 |
| | concept | 45 | 73% | 89% | 96% | 0.819 |
| | paraphrase | 22 | 55% | 68% | 73% | 0.615 |
| | figure | 23 | 61% | 87% | 91% | 0.748 |
| | version | 8 | 100% | 100% | 100% | 1.000 |
| | all | 146 | 74% | 90% | 93% | 0.820 |

The new questions score above the old ones, and the cause is not known. Their
authors read the answer first, as the old ones did, and the tool family's
manuals are made of small entries (a variable, a command or a message each)
whose first line names the thing a question names, which a lexical index
matches well. The old set's paraphrase row (45% at rank 1) is still the
weakest, and nothing new measured here changes it.

Every new question that did not rank first was read against what ranked above
it before it was recorded. Six answers, in five questions, were added where
another section answers as well, each with a note in the question file:

- `report_widget_bottleneck` (q59): the command's own man page in the
  command reference ranked first and answers the question.
- `widget_multi_input_tied_filter` (q63): the variable's man page in the
  variable reference ranked first and lists the same values; the user guide's
  continuation chunk is a second answer.
- `gadget_create_pref_key` (q79): the question names no tool and a second tool's
  reference documents the same option in the same words.
- A ring against a hierarchical architecture (q104): the two sections say in
  the same words that only a complete ring can be bypassed.
- Defect test summary table (q110): a sibling guide's table says the same as
  the other guide's; the question names no product.

Four new questions still miss, recorded as they are: q66 (extracted timing
models and level shifters, a reworded question: nothing in the top ten was
found to answer it), q72 (names no option or tool; one tool's
minimum period section ranks first, and the question was first filed as
`identifier` although it names no identifier, so its kind was changed to
`paraphrase` after the first score, the rank unchanged), q78 (rank 9: the user
guide's ECO flow sections outrank the command that writes the session) and f22
(a figure whose words are raster and OCR read badly). The six old misses stand
as before (q01, q04, q25, q30, q34, f09).

## Lexical search: two changes, measured together

Right section in the top five (hit@5) and mean reciprocal rank, through
`search_docs`' defaults — ten results, at most five per document:

| index | falls back to OR | identifier | concept | paraphrase | hit@1 | hit@5 | MRR |
|---|---|---|---|---|---|---|---|
| unstemmed | when AND finds nothing | 92% | 85% | 55% | 54% | 82% | 0.673 |
| unstemmed | when AND returns < 10 | 100% | 95% | 55% | 54% | 89% | 0.699 |
| stemmed | when AND finds nothing | 85% | 70% | 73% | 53% | 77% | 0.632 |
| **stemmed** | **when AND returns < 10** | **100%** | **90%** | **73%** | **60%** | **91%** | **0.724** |

The old fallback failed four questions the same way: one chunk happened to
contain every word, a generic one like "option" included, so AND returned a
single wrong result and the fallback never ran. Stemming alone made that worse
— broader AND matches pre-empt the fallback more often — which is why the two
changes ship together. A third variant, AND results first and OR results after
them, matched these totals unstemmed but ranked answers lower when stemmed.

On 57 questions one question is 1.75 points. Read the per-question changes
(`eval_search.py --json` keeps them), not just the totals.

## Experiments left off

Two changes to the index are built, tested and off by default. Both were
measured on 2026-11-12 (next section); choosing a default is a separate
decision from building them, and is the user's.

- `build_search_db.py --body-without-breadcrumb` indexes a chunk's text without
  its first line when that line is its breadcrumb. The breadcrumb has a column of
  its own (weight 3), so with the line in the body as well it counts twice.
- `build_search_db.py --ident-index` keeps each chunk's identifier-shaped words
  whole in a second index. A query naming one gives the chunks that hold it a
  further boost of 3.0 in the server, on top of the entity and heading rules.

Measure each against the default on the same questions with
`eval_search.py --compare`. Adopt one only if identifier hit@1 rises and no kind
falls.

The BM25 weights, `(10, 8, 3, 1, 1)`, stay as they are. Tuning them on the 76
questions they were scored on measures nothing: any weights can be fitted to
the questions that chose them. They are worth revisiting once there are
held-out `real` questions, asked by someone who had not read the answer.

## Index-only measurements (2026-11-12)

Four changes that need no reconversion, each scored on the 146 questions of the
whole-corpus baseline above against a control: an index rebuilt from the same
converted corpus with the code on `main` (`1fa341f`), which reproduces
the live corpus's index exactly (74% hit@1, 90% hit@3, 93% hit@5, MRR 0.820,
26,491 chunks). One scratch index per measurement, built with `--out` into a
work copy of the corpus; `eval_search.py --compare` read question by question.

| change | what was built | hit@1 | MRR | questions that moved |
|---|---|---|---|---|
| control | `main` | 74% | 0.820 | |
| `--body-without-breadcrumb` | flag on | 73% | 0.813 | 3: q23 1 to 2, f15 1 to 2, q78 9 to 10 |
| `--ident-index` | flag on | 75% | 0.824 | 1: q74 2 to 1 |
| front matter demoted by its whole heading | index built with the old rule (any heading starting with a front-matter word) restored | 74% | 0.820 | none |
| entity named inside a question is boosted | server with the old rule (only a query that is the entity, or a prefix of it) restored, control index | 74% | 0.822 | 1: q103 2 under the old rule, 5 now |

Per kind (hit@1, control to flag): `--ident-index` raises identifier from 85% to
88% (one question, q74) and no kind falls; `--body-without-breadcrumb` leaves
identifier at 85% and lowers concept from 73% to 71% and figure from 61% to
57%. The rule on record is that a flag is adopted only if identifier hit@1
rises and no kind falls: `--ident-index` meets it on one question, which is a
small basis, and `--body-without-breadcrumb` does not. The user kept
`--ident-index` off (2026-11-30): one question is within the noise floor
measured in "Docling against the prose path" below.

The last two rows are the changes already on `main`, measured by putting the
old rule back, so "moved" reads old rule to current. Demoting front matter by
its whole heading changed no rank on these questions (none of them is answered
by a section whose heading merely begins with "Index" or "Contents"). The
entity rule moved one question the wrong way: q103 ("what clock timing does
widget_drc assume ...", answered in a 227-page guide) ranked 2 under the old
rule and 5 now; nothing moved the other way. The rule exists for questions such
as "what does set_widget_configuration do", of which this set has few that the
old rule missed; one question is the whole difference.

## Orphaned sub-chunks

Eleven questions have as their answer a chunk headed only "Arguments", "Note",
"Example 1", "Syntax" or "What Next" — failure mode 1. All eleven were found in
the top five: in this corpus each such chunk still carried its command's name
as a running header, which furniture stripping keeps because single-token lines
are never furniture. Finding them was not the problem; attributing them was,
and a running header is luck, not a guarantee. The two manuals holding eight of
the eleven have since been rebuilt with `rebuild_reference.py`, which names the
command on every such chunk — see "What rebuilding the two reference manuals
changed" below. The other three sit in a 498-page prose guide and a 457-page
rules reference, which were not rebuilt.

## Semantic search: measured, and not built

After the two lexical changes, 5 of 57 text questions missed the top five —
three reworded, two naturally worded — so an embedding index had under nine
points to win, nearly all on questions that avoid the manual's own words.

It won none of them. On the rebuilt corpus, every chunk embedded as overlapping
1,200-character passages prefixed with the section's breadcrumb (44,935
passages), with BAAI/bge-small-en-v1.5 on CPU, scored against all 76 questions:

| ranker | identifier | concept | paraphrase | figure | hit@1 | hit@5 | MRR |
|---|---|---|---|---|---|---|---|
| BM25, as shipped | 100% | 90% | 73% | 95% | **71%** | **92%** | **0.803** |
| embeddings alone | 85% | 80% | 45% | 74% | 57% | 75% | 0.654 |
| reciprocal rank fusion of both | 96% | 90% | 73% | 84% | 64% | 88% | 0.753 |

Fusion rescued a handful — one reworded question from rank 21 to 2 — and
demoted more: three identifier questions from rank 1 to 5 or worse, two figure
questions from the top three to 12 and 27. The kind embeddings exist for,
reworded questions, did not move at all. Manual text is identifier-dense
jargon, and a general-purpose small model blurs exactly what BM25 matches
exactly.

What was not tried, so this does not rule out: a larger or domain-tuned model;
fusion weighted towards BM25, which would be tuned on the same 76 questions it
was then scored on; and passages carrying figure OCR text, which the index
searches and the embeddings here did not — part of the figure gap is that.
None is worth the cost on this evidence: 74 minutes to embed the corpus on this
machine, a model download and a dependency, and a re-embed after every
conversion. Real users' questions (kind `real`) missing in a way this test set
does not would be the reason to revisit.

## What a client reads to reach the answer

`eval_search.py --cost` counts the characters a client takes in on the way to
the answer, through the tools as they ship. The live corpus (34 documents,
26,491 chunks), read through its live index, all 76 questions, 70 of which reach
their answer in the top ten (ranking as before: 68% hit@1, 92% hit@5, MRR
0.789):

| characters | median | mean | 90th percentile |
|---|---|---|---|
| the page of results `search_docs` returns | 5,384 | 5,392 | 5,877 |
| the answer's section, `get_section` whole | 4,924 | 5,160 | 8,547 |
| the answer's section, `get_section` with `query` | 4,243 | 4,186 | 5,865 |
| page + the answer's section, whole | 10,222 | 10,552 | 13,929 |
| page + the answer's section, passages | 9,618 | 9,579 | 11,217 |
| page + every section read down to it, whole | 11,334 | 11,947 | 16,958 |
| page + every section read down to it, passages | 10,138 | 10,862 | 15,965 |

(3.5 characters is about a token. The "whole" rows are what `get_section`
returned before it took a `query`: the same code path, unchanged.) Of the 70, 23
answer sections were narrowed; the other 47 came whole, because they fit in the
4,000 character budget or because the passages would have been over three
quarters of the section. Passages save 6% of the median, 9% of the mean and 20%
at the 90th percentile of reaching the answer. The results page, not the
section, is the larger half of the cost, and passages do not touch it.

### Holes inside lists

The first version of the passages split a section at blank lines. The converter
puts a blank line between every bullet and the paragraph that explains it, and
keeps no indentation, so a list is many small blocks, and the scorer kept some
and dropped the ones between: the answer to "what kinds of black boxes does
a named synthesis mode support?" came back with the explanation of
its first kind missing, in the middle of the list that is the answer. Measured
on the 30 answer sections that version narrowed, counting each gap that has text
on both sides and a list item, a lead-in (a paragraph ending in a colon) or a
heading right beside it:

| | narrowed | gaps | beside a list, lead-in or heading | sections with one |
|---|---|---|---|---|
| first version | 30 of 70 | 71 | 32 (24 list, 8 lead-in or heading) | 17 |
| now | 23 of 70 | 18 | 0 | 0 |

Two rules did it, and neither did it alone:

- A list is one passage: its lead-in, the items, the paragraphs between items
  (at most two in a row, never a heading) and one paragraph after the last
  item, when that is no longer than 2,000 characters. A longer list is cut
  where the scorer says, because narrowing has to cut somewhere. A passage also
  never ends on a heading or a lead-in, so what it introduces goes with it.
- A gap of at most 900 characters between two chosen passages is returned, not
  marked: the marker says something is missing, and a short gap costs less to
  return than to explain.

Swept on the same 76 questions, with the list limit at 0, 1,500, 2,000 and
3,000 characters and the gap at 0, 300, 600, 900 and 1,200: the list rule alone
(2,000, no gap) left 9 gaps beside a list in 6 sections; the gap rule alone (900,
no list rule) left 9 in 7; together at 600 they left 5 in 4; together at 900
none (every row of the sweep also has the rule that a passage never ends on a
heading or a lead-in). The values were picked from that sweep on those
questions, so they are fitted to them: 900 is the smallest gap tried that left
no hole, and a different manual could still show one. The cost of choosing them
is the saving above, which was 7%, 12% and 24% before.

What this does not say: that the passages hold the answer. The questions carry
no answer text, only which section answers, so the check is a proxy. Of the
question's words that the whole section holds, the narrowed ones kept 99.4% on
average and at worst 86% (one of the 23 lost a word). That is a floor on
recall, not recall; the queries here are the full questions, and a client that
passes two keywords narrows differently. Reading seven of the narrowed sections
(black boxes, an automatic mode, two command options, a plus-argument, a path
report and a pin mapping) against their questions, each still held what the question asks. Real use
(`real` questions) is what would show passages leaving the answer out.

## Figures

`extract_figures.py` then `ocr_figures.py` over all 24 manuals:

| | figures | |
|---|---|---|
| found | 4,150 | |
| captioned | 2,945 | 71% |
| tied to a section by caption | 2,942 | 99.9% of captioned |
| tied by its page | 87 | where the page belongs to one section |
| tied by the paragraph above | 580 | |
| not tied, served by page | 541 | 13% |
| with drawn labels (vector) | 764 | 18% |
| words read by OCR | 3,284 | 97% of the 3,386 with no text layer |

Which fallback applies depends on the converter. Where chunks carry page
numbers, the figure's page decides — but only where that page belongs to one
section: checked against the caption, that is 100% right on an unshared page
(26 figures) and 76.7% where one entry ends and the next begins on the same one
(344), so a shared page ties nothing and the figure is served by page instead.

Checked against the caption on the 1,656 figures that have both, the context
method picked the caption's section 97.5% of the time. Its disagreements are
near-misses: the paragraph above a figure closes one section while the caption
opens the next, often because pymupdf4llm made the caption a heading of its
own. Four documents have no captions at all, and there context tied 233 of 341
figures — once it was allowed past the window after the previous figure. Held
to that window, one of them had 5 of 113 tied.

The layout model is the cost, ~0.2 s a page, and the pre-filter keeps it off
pages that cannot hold a figure: the 3,202-page command reference needed it on
5. Its ONNX sessions are created when `pymupdf.layout` is imported, each with a
thread per core, so parallel jobs ran every document about six times slower
than one job alone (283 s against 1,830 s for the same guide). A thread cap did
nothing while it was installed after that import; installed before it, a
586-page guide went from 1,552 s to 82 s.

### Does figure text help search?

All 76 questions against three indexes built from the same `figures.json`
files, stemmed, with the OR fallback:

| figure text in the index | identifier | concept | paraphrase | figure | hit@1 | hit@5 | MRR |
|---|---|---|---|---|---|---|---|
| none | 100% | 90% | 73% | 74% | 61% | 87% | 0.719 |
| captions + drawn labels | 100% | 90% | 73% | 74% | 61% | 87% | 0.719 |
| + OCR of raster figures | 100% | 90% | 73% | **95%** | 63% | **92%** | 0.749 |

Captions and drawn labels change nothing: the caption is already a line of the
section's text, and so, as picture soup, are most vector figures' labels. OCR
is what moves figure questions — 14 of 19 in the top five to 18 of 19 — by
making findable the words that exist only as pixels: block names in a block
diagram, the steps of a repair flowchart, the headings of a table screenshot.
It cost the text questions nothing; one moved from rank 4 to 5. The figure
question still missed asks about waveform signal names, which OCR reads worst.

### Figure descriptions: not generated

A vision model's description of each of these 4,150 figures would cost roughly
$35–40 (Claude Opus 5 through the Batch API, about 2,000 tokens in and 300 out
a figure). After OCR it has one figure question left to win on this set, and an
agent that finds the section looks at the figure itself through `get_figure`.
Worth revisiting only if real questions keep missing figures that OCR reads
badly — waveforms and dense schematics.

## What rebuilding the two reference manuals changed

The 3,202-page and 6,414-page command references had been converted with
`convert_manual.py`, so no chunk in this corpus carried a page number or the
name of the command it documented — failure mode 1, live, in the two manuals
most exposed to it. Rebuilt with `rebuild_reference.py`:

| | 3,202-page reference | 6,414-page reference |
|---|---|---|
| chunks | 856 → 1,645 | 6,393 → 4,511 |
| naming their command | 0 → 1,643 (99.9%) | 0 → 4,246 (94.1%) |
| carrying page numbers | 0 → all | 0 → all |

Every bare `Description` or `Arguments` chunk in the 3,202-page reference now names its command and
carries a `Title › command` breadcrumb; the two chunks that name none are the
copyright pages. Across the corpus the index went from 14,860 chunks and no
entities at all to 13,767 chunks and 2,653 entities, so `lookup_entity` answers
here for the first time.

On the same 76 questions, the gain is in the first result rather than the page:

| | before | after |
|---|---|---|
| hit@1 | 63% | **71%** |
| hit@5 | 92% | 92% |
| MRR | 0.749 | **0.802** |
| identifier hit@1 | 69% | **85%** |

The rebuild renames every section in both manuals, which breaks any test
question pointing into them and every figure link in the 6,414-page reference. The answers
were remapped by matching each old chunk's text, kept in `.rebuild-backup`,
against the new sections (`scripts/remap_answers.py` does that now); the
figures were re-extracted. Budget for both after any rebuild.

## Reconverting the 6,414-page reference with entries kept whole (2026-11-12)

The 6,414-page command reference had 3,070 chunks (of 4,511) carrying the page
footer "N-NNN Edition 2026.2", 104 chunks headed by one command and
owned by another (examples cut one bold command line per chunk, 110 bytes
each), 23 chunks that were only a breadcrumb, and 66% of owned chunks naming
their owner. It was reconverted in a work copy with two changes to the
converter: a footer made of plain words and a changing number is page furniture
(a line holding an identifier, an option or a number glued to letters is not),
and the pieces of one entry are packed back up to 9,000 characters. Figures
were extracted again and read with Tesseract. The live corpus was not touched.

| `check_corpus.py`, 6,414-page reference | before | after |
|---|---|---|
| chunks | 4,511 | 2,339 |
| median chunk, characters | 1,258 | 4,527 |
| chunks holding page furniture | 3,070 | 0 |
| heading mismatches | 104 | 1 |
| empty chunks | 23 | 0 |
| owned chunks that name their owner | 66.3% | 90.0% |
| chunks attributed to a command | 94.1% | 92.7% |
| figures tied to a section | 89.1% (513) | 95.9% (513) |
| PDF words found in chunks (30 sampled pages) | not measured | 93% |

The one mismatch left is a false positive of the checker: the entry
`report_widget_configurations` prints an example whose script has a bold line
`set_widget_pins...`, which the checker reads as another entry's heading.
Attribution fell by 1.4 points because the pieces that used to be orphans are
now inside the entries they belong to, but 7.3% of the chunks (171) are still owned
by none: the front matter, contents and lists of figures, and the chapters that
are not command entries.

Figures: 370 tied by caption, 122 by page, 21 by neither. On the 247 captioned
figures the page method picked the caption's section every time.

Search, on the 138 text and figure questions (the 8 `version` questions are
left out: this branch's `eval_search.py` does not read them), against the
index of the unchanged copy, `--compare` read question by question:

| | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|
| before | 72% | 89% | 93% | 0.810 |
| after | 72% | 88% | 92% | 0.804 |

Six questions moved, and two of them are the reconversion's: q42 (which
WidgetMux property is the final-word output pin) fell from 1 to 3,
because its continuation chunk and the examples chunk, which also hold the
word, now rank above the chunk with the property's description; q11 (a message
printed during rules checking) rose from 2 to 1, because the reference
result that outranked the guide was a one-line fragment of the
`report_widget_configurations` example, a chunk of its own, and is now inside that
entry's chunk, which ranks lower. q05 fell from 3 to
5 as other reference chunks moved above it. Three questions about other
manuals (f20, q103, q78) moved by one rank or two with no change to their
documents: BM25 scores depend on the whole index, and 2,172 fewer chunks change
the average length and every term's frequency. The answer to "did cleaning the
reference help search" on this set is therefore: no measurable change, with
one question a little worse and one a little better. What it bought is in the
structural table above. Two things this does not show: that an agent finds an
entry's example sooner (the chunks hold whole entries now), and what packing
costs entries that used to be chunks of their own (a packed chunk keeps the
heading of its first piece).

### Why the 457-page rules reference ties 34% of its figures

49 of its 74 figures are tied to no section. Every one of the 49 sits on a page
that holds two sections (the median page belongs to two sections), and none has a caption (DRC rule diagrams are
drawn without one). The page method ties a figure only where the page belongs
to one section, because on a shared page it was right 76.7% of the time, so it
declines, and with no caption nothing else applies. The 25 figures on a page of
one section are tied. Nothing was changed. The figures are still served by
page.

### The 2,935-page command reference

Not reconverted. The plan called for it only if the checker or the new
questions showed the Tcl-comment scraps hurting: the checker's two warnings for
it are 3 chunks with furniture and its owner-named share (88.5%, under
the 90% line), and of the 6 new questions answered there, 5 are in the top five
and the sixth (q78) ranks 9 behind user-guide sections, not behind a scrap.

## Furniture pass and empty chunks, in place (2026-11-12)

`enrich_chunks.py --dry-run --list-furniture` over both collections of a work
copy, the lists read, then applied to the five documents whose lists were
running titles, page numbers and page labels and nothing else: a 498-page
prose guide (491 copies of its running title), two editions of one guide of 216
and 286 pages (the title cut by highlight tags around its apostrophe, and
"N-N Edition 2026.2"), a 976-page guide (462 page labels, chapter and appendix)
and a 478-page guide (465 running titles and 465 bare page numbers). The first
dry run found nothing in the two editions because of the apostrophe, and left
the appendix labels ("A-12 ...") of the 976-page guide; both were fixed in
`enrich_chunks.py` and the pass repeated.

| `check_corpus.py`, 34 documents | before | after |
|---|---|---|
| chunks holding page furniture | 4,088 | 23 (a 2,429-page guide 17, a 1,168-page guide 3, the 2,935-page reference 3) |
| warnings | 40 | 32 |
| empty chunks | 12 outside the 6,414-page reference (a 780-page guide 2, a 1,024-page guide 5, a 326-page guide 5) | 12 |

The 23 left are a standalone "Feedback" line in the 2,429-page guide's contents
and running titles `enrich_chunks.py` does not recognise; they were not
touched. Scored on the 138 text and figure questions after this pass and the
reconversion of the 6,414-page reference above: 71% hit@1, 88% hit@3, 92% hit@5, MRR 0.801 (before: 72%,
89%, 93%, 0.810). Besides the reference's questions, q110 moved from 1 to 2 and
f05 from 5 to 4, both in documents whose chunks lost furniture.

Empty chunks: the cause is a line of a printed script or a table rule that the
text layer sets flush left ("#  ------  -----", a bare "#"), which the chunker
cut at as a heading and left as a chunk of one line. The fix (a heading must
hold a letter or digit) is in `convert_manual.py`, so it reaches a document only
when that document is converted again: reconverting the 780-page guide in the
pilot below left no empty chunk (the other two were not converted). The 12 stay in the work
copy until they are.

## Prose pilot: `convert_manual.py` against Docling (2026-11-12)

Three prose manuals converted two ways in copies of the work corpus and each
copy indexed whole: (a) `convert_manual.py --shape prose` as it is on `main`,
then `enrich_chunks.py` (which writes the breadcrumbs; without it every chunk
fails the checker's breadcrumb check), figures extracted again and read with
Tesseract; (b) `convert_docling.py` (Docling was already installed), same
figure steps. The three are a 227-page guide, a 1,168-page guide and a 780-page
guide. Docling stopped on the 780-page guide twice, once inside
a batch and once alone, with a segmentation fault in the layout model's
convolution ("not enough memory: you tried to allocate 13,107,200 bytes"); the
unchanged conversion stands in for it below. Content is `check_corpus.py`'s
share of 30 sampled PDF pages' words found in the chunks claiming the page.

| | current (no pages) | (a) `convert_manual.py` | (b) Docling |
|---|---|---|---|
| **227-page guide** chunks / median characters | 81 / 5,076 | 152 / 314 | 46 / 8,647 |
| pages on chunks | 0% | 100% | 100% |
| figures tied to a section | 97.7% | 100% | 97.7% |
| content | 98.1% | 94.5% | 96.0% |
| `--strict` | WARN (no pages) | ok | ok |
| conversion time | | 61 s (0.27 s a page) | 148 s (0.65 s a page) |
| **1,168-page guide** chunks / median characters | 402 / 5,520 | 691 / 459 | 226 / 8,660 |
| pages on chunks | 0% | 100% | 100% |
| figures tied | 92.9% | 98.7% | 99.1% |
| content | 99.0% | 95.7% | 95.3% |
| `--strict` | WARN | ok | ok |
| conversion time | | 271 s (0.23 s a page) | 668 s (0.57 s a page) |
| **780-page guide** chunks / median characters | 765 / 1,256 | 442 / 1,799 | crashed |
| pages on chunks | 0% | 100% | |
| figures tied | 99.1% | 100% | |
| content | 100% | 99.9% | |
| `--strict` | WARN (empty chunks, no pages) | ok | |

Search, 138 text and figure questions, whole index each time (the questions in
these three manuals are 12 of them):

| | hit@1 | hit@3 | hit@5 | MRR | median characters to reach the answer, page + section whole / with passages |
|---|---|---|---|---|---|
| current | 71% | 88% | 92% | 0.801 | 9,921 / 9,528 |
| (a) | 70% | 88% | 91% | 0.795 | 10,117 / 9,618 |
| (b) | 72% | 88% | 91% | 0.804 | 10,117 / 9,616 |

Moves against the current conversion: (a) q09 1 to 4 (1,168-page guide), q03 1
to 2 (780-page guide), f12 2 to 1, q05 5 to 6 and q103 6 to 7 (documents not converted);
(b) f12 2 to 1, q05 5 to 6, q103 6 to 7. Nothing in (b) moved a question
of the converted manuals, which is no evidence for it: only two manuals were
converted and each has few questions. The cost of reaching the answer is
within 2% of the current conversion either way.

What the table shows and does not. Both converters give every chunk a page, pass
the strict check once the breadcrumbs are there, and tie the same or more
figures. Chunk shape differs a great deal: `convert_manual.py` cut the 227-page guide into
chunks with a median of 314 characters (the current ones: 5,076), where Docling
merges to about 8,650; the retrieval numbers above do not tell which suits an
agent better. Content found in the chunks fell by 3 to 5 points for both on
the 227- and 1,168-page guides; the sample is 30 pages, so a difference of that size is one
page's words, and which words were lost was not read. Docling is 2.4 times
slower, needs several gigabytes, and failed on one of three. Which converter
the older editions get is the user's decision.

## Prose chunk size: cause, fix, and the pilot redone (2026-11-12)

The first pilot cut the 227-page guide into 152 chunks with a median of 323
characters (51 under 200) and the 1,168-page guide into 691 with a median of
473, against 5,231 and 5,650 in the work copy's existing conversions (the live
corpus's).

**Cause.** Not a change in the code. `convert_manual.py` was run on the 227-page guide at
eight commits from the first (`6c2e7d0`, 2026-08-09) to `dbe40aa`: every one
gives 152 to 156 chunks with a median of 281 to 362, so the chunker has cut
there since it was committed. The first commit's output has the same
`full.md` as the live conversion (401,597 characters, the same 88 level-1 and 34
level-2 headings), so the difference is in the chunking, not the extraction:
the manual sets its captions and callouts in a larger font, pymupdf4llm writes
them as `#` and `##` lines, and the chunker cuts at each. The live conversion of
that guide has 81 chunks and its sections folder is dated 2026-08-09 21:09,
before the first commit; no committed version of the chunker reproduces its
boundaries (variants of the top-level split matched 68 of its 79 chunk starts at
best), so it was written by an earlier version that is not in git. Joining a
chunk smaller than 500 characters to the next gives 82 chunks for the 227-page
guide and 397 for the 1,168-page one, against the live 81 and 402.

**Fix.** `pack_small` in `convert_manual.py` joins a chunk under `MIN_CHUNK`
(500 characters) to the one after it, never past `MAX_CHUNK` and never across a
chunk that opens a bookmarked section (its heading, without numbering and
emphasis, is a title in the PDF's outline). A joined chunk starts at its first
piece's heading and ends at its last, so it is a slice of the text and its pages
come from `trim_span` and `page_range` as before. Test 11e fails without it. The
fixture method (convert every fixture PDF with `main` and with the change,
`diff -r`): the only difference is the manifest's timestamp, except in `tiny`
(a reference below the command threshold, converted as prose), whose
SYNTAX and ARGUMENTS pieces under 500 characters now join their entry's heading.

### Three arms on the same three manuals

Current is the work copy's existing conversion. Fixed is `convert_manual.py` with
`pack_small`, then `enrich_chunks.py` for the breadcrumbs. Backfill is a
prototype (not repo code) that leaves the existing chunks as they are and adds
`page_start` and `page_end` by matching each chunk's opening and closing words
against the PDF's page text. Content is `check_corpus.py`'s share of 30 sampled
pages' words found in the chunks claiming the page.

| | current | fixed `convert_manual.py` | in-place backfill |
|---|---|---|---|
| **227-page guide** chunks / median / under 200 | 81 / 5,231 / 5 | 82 / 4,007 / 0 | 81 / 5,231 / 5 |
| pages on chunks | 0% | 100% | 100% (97.5% matched, 2 chunks from the next one's page) |
| figures tied | 97.7% | 100% | 100% |
| content | 98.1% | 94.5% | 96.4% |
| `--strict` | WARN (no pages) | ok | WARN: 1 figure on the page after its section |
| **1,168-page guide** chunks / median / under 200 | 402 / 5,650 / 26 | 397 / 5,433 / 1 | 402 / 5,650 / 26 |
| pages on chunks | 0% | 100% | 100% (94.0% matched; 24 from the next, 3 ends widened) |
| figures tied | 92.9% | 98.7% | 98.4% |
| content | 99.0% | 95.7% | 96.4% |
| `--strict` | WARN (3 furniture, no pages) | ok | WARN: 2 figures, the 3 furniture |
| **780-page guide** chunks / median / under 200 | 765 / 1,285 / 163 | 269 / 6,716 / 0 | 765 / 1,285 / 163 |
| pages on chunks | 0% | 100% | 100% (98.7% matched, 10 from the next) |
| figures tied | 99.1% | 100% | 99.4% |
| content | 100% | 99.9% | 99.9% |
| `--strict` | WARN (2 empty, no pages) | ok | WARN: 2 empty (not touched), 1 figure |

The fixed 780-page guide is coarser than the existing one (269 chunks, median 6,716,
against 765 and 1,285): the existing conversion cut it finer than any version of
this chunker does, and the fix does not bring that back.

Search, 138 text and figure questions, whole index each time, `--compare`
against the current conversion:

| | hit@1 | hit@3 | hit@5 | MRR | median characters to the answer, whole / passages |
|---|---|---|---|---|---|
| current | 71% | 88% | 92% | 0.801 | 9,921 / 9,528 |
| fixed, first pilot (no `pack_small`) | 70% | 88% | 91% | 0.795 | 10,117 / 9,618 |
| fixed | 70% | 88% | 91% | 0.795 | 10,117 / 9,620 |
| backfill | 70% | 88% | 92% | 0.797 | 9,942 / 9,528 |

`pack_small` changes the sizes (above) and moves one of the first pilot's five
questions (q09, 4 to 3); the others move as before, so they were not about size.
q09 (hybrid flow, scan cells outside any subpartition) goes from 1 to 3 because
its answer phrase sits at the start of an 8,398-character chunk of the current
conversion and, in the fixed one, in two chunks of 603 and 3,640 characters; the
sentence that answers it ("If some scan cells exist in a top-level partition but
...") is in one chunk that ranks 2, so by that sentence the move is 1 to 2. q03
(the 780-page guide: when random patterns stop) goes from 1 to 2 because the answer's
2,315-character chunk of the current conversion is part of an 8,947-character
one in the fixed. f12 rose (2 to 1) and q05 and q103 fell by one in manuals
that were not converted. An answer written as a phrase moves with the chunk
boundaries, so a comparison between two chunkings is a comparison of where the
phrase landed.

Backfill, built with the new `figures.json`: one move among the 138, f15 1 to 2.
The bodies are the current ones, so the cause is not the text: with the page
numbers backfilled and the old `figures.json` the index moves no question; the
new one ties 30 more figures of the 1,168-page guide (and 1 each in the others) to sections
by their pages, which puts their text into those chunks. So "0 rank changes"
holds for the backfilled pages and not for the figures they let
`extract_figures.py` tie.

Where the fixed arm and the backfill have a chunk with the same heading (48
pairs in the 227-page guide, 241 in the 1,168-page one, 175 in the 780-page one, matching the n-th chunk of
each heading), the start pages are equal in 87.5%, 85.1% and 92.0%, and within
a page in 91.7%, 88.0% and 94.3%. Most of the rest are not disagreements about
one chunk: repeated headings ("Contents", "Table of Contents", "List of
Figures") pair different pieces. Of the 43 pairs more than a page apart, each
chunk's start words are on the page named for it in 39 of 43 (fixed) and 38 of
43 (backfill), so both are mostly right about their own chunk.

Backfill, of 1,248 chunks: 1,212 (97.1%) were matched by their opening words (the
first 8 words, then 6, 5, 4, searched from where the previous chunk began, trying
up to 40 words into the chunk). 36 more are chapter-title stubs and front matter
too short to match (33, under 3 words) or had no match (3), and took the page
their next neighbour starts on. 3 chunks' closing words were not found: they got
their start page and an end page no later than the next chunk's. It cannot place
a chunk whose words the PDF's text layer writes differently, and it never looks
backwards, so one wrong early match would take the rest with it (the tool
counted chunks whose start page ran backwards from an earlier one's: none). Not vouched for: the page of a chunk with no match, which is a guess,
and the end page where the closing words matched an earlier repeat (4 figures
sit on the page after their section's backfilled end).

### What the content shortfall is

On the sampled pages of the fixed arm only two are below 90%: p219 of the
227-page guide (87%) and p202 of the 1,168-page guide (89%). The words missing from the chunks that claim a
page are of two kinds, and neither is text the converter dropped. (1) Running
headers and footers the converter's furniture pass removes on purpose:
"feedback", "chapter", and the words of the chapter title on every page
("components", "inserting", "registers"). (2) Words that exist only in PyMuPDF's
reading of the page, not in the chunks: two or three words run together
("delaytest", "periodtest", "variablesetingtest") and words with a doubled
letter missing ("comand", "atribute", "mesage", "controler", "asembly"), which
are the PDF's text layer for table cells and double-letter ligatures and are in
no chunk of the document. Over all 218 pages of the 227-page guide the mean is 93.3% and 49
pages are under 90%; the 1,168-page guide 96.2% and 58 of 1,152; the 780-page guide 100%. The current
conversion scored higher (98 to 100%) because it kept the header lines. Whether
that is a loss depends on whether a header is content: for citing a chapter it
is not. The pages under 90% on all pages were not read one by one; the eight
lowest of each sample were.

## Page numbers in place: `backfill_pages.py` over 23 documents (2026-11-12)

The user decided that existing manuals get pages in place (the pilot above:
reconverting moved five questions, in place moved none). The prototype became
`scripts/backfill_pages.py`. The 23 documents are called guide A to guide W in
the order of the table under "Per document" (guides Q, R and S are three
editions of one guide); the labels belong to this section. It writes only `page_start` and `page_end` to the
manifest (bodies, `full.md`, file names and headings are not opened for
writing), copies the manifest to `.rebuild-backup/manifests-<date>-pre-pages/`
first, and has `--dry-run` and `--redo`.

**What differs from the prototype.** Matching is on characters, not words: both
texts are cut to lower-case letters and digits with every run of one repeated
character collapsed, so a text layer that runs words together or drops a doubled
letter ("comand") still matches. A chunk's start is estimated from every probe
slid along its first 600 characters, and the estimate the most probes agree on
is taken (ties: nearest where the chunks before it leave off). That fixed two
real mistakes found while building it: a table header that is the same in a
dozen tables (guide J, the one `--strict` FAIL of the first run), and a
cross-reference to the next chapter inside the previous chunk's "Related
Topics". The end is the last words of the chunk found between its start and the
next chunk's, no nearer than 0.6 of the chunk's length from its start (a 7,914
character chunk had ended on its own first page, on an earlier repeat of its
closing words: guide R, p131). A start more than 150,000
characters beyond where the search stands must be confirmed by a second probe,
so one repeated phrase cannot carry every later chunk with it. A chunk is still
never searched for behind the previous one's start, so a wrong early match is
bounded by that confirmation, not undone; the run found no chunk whose start
page ran backwards (`pages-backwards`: none in 23 documents).

**Chunks that cannot be matched** (under 3 words or 16 letters: chapter titles,
front matter; 189 of 7,647) sit between two placed chunks. If the one before
ends on the page the one after starts on, the page is known and not flagged
("bounded", 57). Otherwise the chunk takes the page the next one starts on, and
the manifest says so: `"pages_from": "neighbour"` on the section (132). A chunk
whose start was found and whose closing words were not gets `"page_end_from":
"neighbour"` where its end page differs from its start (35; the end is the page
the next chunk starts on, an upper bound). `manifest.schema.json` allows both
and a `pages_backfill` record of the counts. Nothing was left unplaced (0).

How far a guess can be off: a flagged chunk lies between the previous chunk's
end page and the next chunk's start page. That gap is 0 or 1 page for 89 of 118
(75%), 2 for 21, 3 to 5 for 8 (14 more sit at the edge of a document), so the
page given is within two pages of the truth for 110 of 118 (93%).

**`check_corpus.py` knows the flag** (`pages_from_neighbour` in the metrics; test
18b fails without it): a guess is not held to the outline, because
`ancestor-contradicts-pages` and `entity-contradicts-pages` are FAILs and a
chapter stub can sit on a different page from the outline's entry. It does not
warn on the flag: 132 chunks in 23 documents are stubs. **The server does not
know it**: a stub's citation reads "p. N" with N the page its chapter starts on,
which is where a reader would look. If a flagged page proves misleading in use,
the server could print "p. ~N"; there is no evidence yet.

### Accuracy

Two measurements, neither a gold standard.

*Against the PDF's outline.* A chunk whose first heading equals exactly one
bookmark title has that bookmark's page as its true start page: 4,060 of the
7,647 chunks. The start page equals the bookmark's in 96.6% (3,920) and is
within one page in 97.0% (3,937); lowest guide J 86% and guide G 87%.
Most misses are false golds: the table of contents is cut into many chunks all
headed "Contents" (23 of guide G's 30 misses; without them 96.6%). The
prototype on the three pilot manuals scored 176 of 196, 29 of 33 and 417 of 429
against 180, 30 and 422 here.

*Chunk words on the claimed pages*, the spot check from the pilot (a stride
sample of the chunks; the first 12 distinct words of 4 letters or more must be
on the start page, 75% of them, and the last 12 on the end page or the one
before): the pilot's 227-page guide (guide B) 78 of 79, its 1,168-page guide
(guide D) 182 of 188, its 780-page guide (guide L) 191 of 193 (prototype:
78, 183, 193). The pilot's "47 of 54" on the 227-page guide was taken with a
rule that was not recorded and is not comparable. Every sampled chunk has its
words somewhere in its page range (guide B 79 of 79).

The end page is the weaker half. It can be a page early or late: a chunk that
closes on the lines naming the previous and next topic (these manuals print
them at a page's foot) ends where those are, and the nearest repeat of ordinary
closing words can be on an earlier page. Guide E's p439 is an
example: the content check reads p439 as 62% in the chunk that claims it,
because the chunk before it is given an end on p437 and the page's first lines
are its tail. Not vouched for: any single end page.

### Per document

All 23 documents with no pages in the work copy: `backfill_pages.py` (23 s in
all), then `extract_figures.py` and `ocr_figures.py`. The two figure scripts
were run over the whole of each collection, because the helper that built the
`--only` list failed; documents that already had pages were extracted again.
"Tied" is `check_corpus.py`'s `figures_attached`. Content is its sampled-pages
share; with pages it compares each sampled page with the chunks that claim it,
without pages with the whole document, so the before and after columns measure
slightly different things.

| document | chunks | matched | end from next | bounded | neighbour | figures | tied before | tied after | content before | content after | --strict after |
|---|---|---|---|---|---|---|---|---|---|---|---|
| guide A | 64 | 63 | 0 | 0 | 1 | 87 | 94% | 99% | 93% | 90% | WARN: figure-outside-section |
| guide B | 81 | 79 | 0 | 0 | 2 | 44 | 98% | 100% | 98% | 96% | WARN: figure-outside-section |
| guide C | 317 | 298 | 0 | 1 | 18 | 225 | 92% | 100% | 100% | 98% | WARN: figure-outside-section |
| guide D | 402 | 378 | 1 | 8 | 15 | 548 | 93% | 99% | 99% | 96% | WARN: figure-outside-section,furniture |
| guide E | 129 | 119 | 2 | 0 | 8 | 113 | 56% | 94% | 98% | 95% | WARN: content-gap,figure-outside-section |
| guide F | 76 | 75 | 1 | 0 | 0 | 51 | 67% | 84% | 100% | 97% | WARN: figure-outside-section |
| guide G | 456 | 413 | 3 | 11 | 29 | 517 | 68% | 97% | 100% | 97% | WARN: figure-outside-section |
| guide H | 47 | 45 | 2 | 0 | 0 | 37 | 86% | 97% | 97% | 97% | WARN: figure-outside-section |
| guide I | 446 | 408 | 3 | 1 | 34 | 263 | 75% | 87% | 100% | 98% | WARN: furniture |
| guide J | 96 | 89 | 3 | 0 | 4 | 120 | 70% | 98% | 100% | 100% | ok: ok |
| guide K | 5 | 3 | 0 | 0 | 2 | 34 | 71% | 100% | 99% | 99% | ok: ok |
| guide L | 765 | 754 | 2 | 8 | 1 | 348 | 99% | 99% | 100% | 100% | WARN: empty-chunk,figure-outside-section |
| guide M | 362 | 358 | 0 | 3 | 1 | 101 | 97% | 100% | 100% | 99% | WARN: figure-outside-section |
| guide N | 518 | 514 | 2 | 0 | 2 | 24 | 100% | 100% | 100% | 97% | ok: ok |
| guide O | 396 | 395 | 0 | 0 | 1 | 165 | 95% | 100% | 100% | 100% | ok: ok |
| guide P | 549 | 537 | 7 | 0 | 5 | 69 | 97% | 100% | 100% | 100% | ok: ok |
| guide Q (2022.4) | 75 | 73 | 1 | 0 | 1 | 41 | 100% | 100% | 99% | 99% | ok: ok |
| guide R (2025.2) | 79 | 78 | 0 | 0 | 1 | 47 | 100% | 100% | 100% | 100% | ok: ok |
| guide S (2026.2) | 292 | 290 | 1 | 0 | 1 | 85 | 93% | 99% | 100% | 94% | ok: ok |
| guide T | 765 | 757 | 6 | 1 | 1 | 151 | 97% | 97% | 100% | 93% | WARN: figure-outside-section |
| guide U | 335 | 332 | 1 | 1 | 1 | 73 | 90% | 100% | 100% | 99% | WARN: figure-outside-section |
| guide V | 1161 | 1143 | 0 | 17 | 1 | 349 | 94% | 98% | 100% | 100% | WARN: empty-chunk,figure-outside-section |
| guide W | 231 | 222 | 0 | 6 | 3 | 159 | 100% | 100% | 100% | 100% | WARN: empty-chunk |

Across the 23: figures tied 3,178 of 3,651 (87.0%) before, 3,562 (97.6%) after;
mean content 99.2% before, 97.6% after. `--strict`: 0 FAIL, 23 warnings: 32
`figure-outside-section` in 13 documents (a figure on a page outside its
section's pages; the check cannot run without pages), 3 `furniture` in guide D,
3 documents with `empty-chunk` (known), 1 `content-gap`. Two documents are still
under the plan's 92% tied: guide F (84%) and guide I (87%). Guide A's
content went 93% to 90%.

### Search

One index (`bf-pages.sqlite3`) from the work copy, 146 quote-only questions, the
control `p4-furn.sqlite3` reproduced first.

| | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|
| control | 73% | 89% | 92% | 0.812 |
| pages in place | 72% | 89% | 92% | 0.808 |

One question moved: f15 (PRPG driving the scan chain inputs, a figure question)
1 to 2. All 123 text questions kept their rank. The cause is the figures, not
the bodies: pages let `extract_figures.py` tie more figures to sections, and a
figure's text is searched with its section (the same move as in the pilot).
## The ten older editions, converted in the work copy (2026-11-13)

The entries of the two `superseded.json` files (an 850-page guide, a 433-page
rules reference and a 1,571-page guide in one collection; in the other, guides
of 820, 394 and 928 pages, the 892- and 844-page editions of one guide, and the
5,132- and 5,204-page editions of a command reference) were moved from
`source/` to `new_docs/` in the work copy, their `superseded.json` entries
removed (both files are now `[]`), and the work copy's index replaced by the
Part 1 index so that only they were new. Then, with the code of `main` at
`fb4ad2a`:

```
python scripts/update_corpus.py <work-corpus> --dry-run --questions <questions> --prose-converter convert_manual
python scripts/update_corpus.py <work-corpus>          --questions <questions> --prose-converter convert_manual
```

The dry run planned what it should: the 433-page rules reference and the two
command-reference editions as references (`--shape reference`), the other seven
as prose, every version read from the cover, every `doc_id` joining the edition
already there. Conversion, enrichment, figures and OCR took several hours, not
timed (the two command-reference editions, 5,132 and 5,204 pages, were most of
it). The run then **stopped at the strict
check, before touching the index**: one FAIL (below). The remaining steps of
the plan were run by hand, with the commands the plan printed:
`build_index.py` per collection, `build_search_db.py --out <scratch index>`,
`mcp_smoke_test.py` (all checks pass), `eval_search.py`. The work copy's own
index was therefore not swapped.

### Per edition

| edition | version (cover) | PDF pages | chunks | median chars | under 200 | pages | figures (tied) | content | owned / named | `<mark>` page labels in chunks | `--strict` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 850-page prose guide | T-2022.03 | 850 | 274 | 6,774 | 20 | 100% | 226 (100%) | 97% | - | 0 | ok: ok |
| 433-page rules reference | T-2022.03 | 433 | 449 | 1,562 | 0 | 100% | 71 (34%) | 98% | 95% / 100% | 0 | ok: ok |
| 1,571-page prose guide | T-2022.03 | 1571 | 430 | 7,719 | 2 | 100% | 489 (92%) | 97% | - | 0 | ok: ok |
| 820-page guide | 2022.4 | 820 | 262 | 6,737 | 0 | 100% | 310 (100%) | 97% | - | 249 | ok: ok |
| 394-page guide | 2022.4 | 394 | 119 | 6,617 | 0 | 100% | 99 (100%) | 96% | - | 116 | ok: ok |
| 892-page guide | 2022.4 | 892 | 252 | 7,166 | 0 | 100% | 115 (99%) | 97% | - | 248 | ok: ok |
| 844-page guide | 2025.2 | 844 | 259 | 6,959 | 0 | 100% | 120 (100%) | 100% | - | 1 | WARN: furniture x3 |
| 5,132-page reference | 2022.4 | 5132 | 2115 | 5,039 | 0 | 100% | 413 (94%) | 97% | 90% / 99% | 1991 | FAIL: entity-contradicts-pages x3, entity-heading-mismatch x1 |
| 5,204-page reference | 2025.2 | 5204 | 2227 | 4,489 | 1 | 100% | 491 (93%) | 100% | 93% / 90% | 1 | WARN: entity-heading-mismatch x4 |
| 928-page guide | 2022.4 | 928 | 302 | 6,306 | 0 | 100% | 303 (100%) | 97% | - | 281 | ok: ok |

Pages are on every chunk of every edition (these went through `convert_manual.py`,
which writes them). Content is the checker's sampled share. The 2025.2 and 2022.4
editions of the command reference have 93% and 90% of their chunks owned by an
entry and 99% and 90% of those name it (2026.2: 93% and 90%).

**The FAIL: the 2022.4 edition of the command reference.** Three chunks (1459
to 1461, pages 3516 to 3526) are owned by "Alpha Rules (A Rules)", whose
bookmark spans 3466 to 3514. The next bookmark, "Beta Mapping and Retargeting
Rules (B Rules)" at 3514, was not found as an entry because the PDF's text layer
writes its heading garbled ("Retar etin Rules B Rules", the `g`s dropped into an
underline tag), so the text of B1 to B14 went to the entry before it. That is
3 of 2,115 chunks; it is a converter limitation (a heading is matched by its
text, not by its bookmark's page) and I did not change the converter. `update_corpus.py`
will stop on this edition for the live corpus until it is fixed or the user
accepts it. Not done: a fallback that takes the bookmark's page when the text
does not match.

**What the checker found and the converter did not do** (all in the edition
named, none fixed here except the first):

- *A bookmark title with a line separator (U+2028)* in 24 titles of
  the 5,204-page reference and 20 of the 844-page guide (2025.2). Written into a
  breadcrumb it ended the first line of 2,167 chunks early for the checker
  (`breadcrumb-file-mismatch` and `furniture` on every one, and `named` inflated
  to 100% because the breadcrumb, which ends in the entry's name, stayed in the
  body). Fixed in `convert_manual.py` (`outline()` collapses whitespace in
  bookmark titles) with test 11f, which fails without it. The two work-copy
  editions were converted before the fix, and the converter was not run on them again.
  Their breadcrumbs, manifest `toc` titles and each chunk's first line were
  rewritten in place with the same collapse (a throwaway script, the manifests
  before kept beside them); a reconversion would give the same
  strings, but that was not run.
- *Page labels written as highlight tags.* `<mark>3516</mark>` is in 1,991 of
  the 2,115 chunks of the 5,132-page reference (2022.4), 249 of the 820-page
  guide's, 116 of the 394-page guide's, 248 and 281 of the 892- and 928-page
  guides' (all 2022.4); 0 or 1 in the 2025.2 and 2026.2 editions. It is page furniture the
  furniture pass does not recognise (it is where the chunks named `mark-3516-mark`
  come from) and `check_corpus.py` does not flag it.
- *Running footers made of words only.* `Command Reference (Sa-Set_l)
  set_widget_options` is on its own line in 1,343 chunks of the 2025.2 edition of
  the command reference and 1,262 of the 2022.4 edition, 0 of 2026.2 (whose
  footer, "N-NNN Edition 2026.2", has a number and was caught). It leaks the *next* command's name into
  an entry whenever the next command starts on the same page.

### What fixing the garbled heading and the furniture did (2026-11-30)

Two changes to the converters (`find_heading` in `convert_manual.py`; page
labels and running headers in `enrich_chunks.py`), measured on copies in
a scratch folder (the corpus was only read). Both editions
were reconverted there with the final code, `convert_manual.py --shape
reference --replace`, as their manifests record, run at the same time:
7,740 s (2022.4) and 7,778 s (2025.2). Tools: pymupdf4llm 1.28.2 (the
editions above were converted with 1.28.0, and patched for U+2028 afterwards).

| | 2022.4 before | 2022.4 after | 2025.2 before | 2025.2 after |
|---|---|---|---|---|
| `check_corpus.py --strict` | 1 FAIL, 1 WARN | **0 FAIL**, 2 WARN | 0 FAIL, 4 WARN | 0 FAIL, 4 WARN |
| chunks | 2,115 | 2,108 | 2,227 | 2,205 |
| distinct entries owning a chunk | 1,250 | 1,250 | 1,295 | 1,296 |
| chunks owned by an entry | 1,914 | 1,909 | 2,061 | 2,039 |
| `<mark>NNNN</mark>` page-label lines | 5,107 | 0 | 0 | 0 |
| "Command Reference (...) name" header lines | 2,985 | 0 | 3,092 | 0 |
| `full.md` characters | 10,138,066 | 9,795,573 | 10,320,597 | 10,091,422 |

The FAIL `entity-contradicts-pages x3` of 2022.4 is gone. Warnings: 2022.4 has
`entity-heading-mismatch` x2 (was x1: `report_widgets`, a bold example line
inside `set_widget_filtering`, is now the heading of its chunk, the page
label that used to be it being gone; the owner is right). 2025.2 has
`entity-heading-mismatch` x3 (was x4) and a new `entity-rarely-named`: 88% of
its owned chunks name their entry, where the running headers, which carried the
next command's name into the chunk, had held it at 90%.

**What the rule took out.** It is not only "Command Reference": a bookmark's
title followed by one changing word is the running header of every chapter that
has one. Of the lines it removed from the per-entry comparison, besides
"Command Reference (...) name" (1,389 and 1,345 in the two editions): 1,635
"Setup Specification X", 423 "Rule Checking X", 88 "Data
Models X", 68 "Parameter Files X", 14 "Network Description Language (NDL) X",
each with a different X on each page.

*`compare_versions` per entry, 2022.4 against 2025.2*: 1,213 entries in both,
1,183 with differences (1,195 before). Lines only in 2022.4: 30,332 before,
23,085 after (7,337 gone: 4,791 page labels, 1,389 "Command Reference"
headers, 1,157 other headers or text that moved from the A rules entry to the
B rules entry). Lines only in 2025.2: 57,181 before, 54,344 after (2,843 gone:
1,345 "Command Reference" headers, 1,498 other headers). Ten drawn at random
from each side: 2022.4, six page labels (`**<mark>4956</mark>**` in
`towidgetport`, ...), two "Command Reference (S) set_widget_matching_options"
and two "Setup Specification LoadWidgetInfo"; 2025.2, six
"Command Reference (...)" headers, two "Rule Checking W_C12" and two
"Setup Specification OCC". All furniture. What is left is real
difference between the releases.

The same on 121-page excerpts of the PDFs (pages 1540 to 1660 of each
edition, 3440 to 3560 of 2022.4 for the A and B rules), `main` against the
branch: header lines 121 to 0 in both editions; the A and B rules excerpt
fails `--strict` with `main` (`entity-contradicts-pages` x3) and is clean with
the branch.

### The furniture changes against search, on a copy of the live corpus (2026-12-01)

The running-header rule works on every document, not only the two editions
above, so it was run over the whole corpus (34 documents, 26,491
chunks; copied twice into a scratch folder, nothing written to the corpus).
A: `main`'s `enrich_chunks.py`; B: the branch's; each run over
every document, the rest of the code the same (both indexes built with the
branch's `build_search_db.py`). `main`'s enrich is a no-op on the 2,429-page
guide (the 446 chunks come out byte for byte as they went in) but not on the others (it
changes 4,552 chunks of the copy), so A is the baseline, not the copy itself.

Seven documents differ between A and B, 1,354 lines stripped in all:

| document | chunks changed | lines stripped | kind (sample) |
|---|---|---|---|
| 498-page guide | 356 of 518 | 700 | `**<mark>354</mark>**`, "Widget Library File **Usage**" |
| 730-page guide | 136 of 549 | 219 | "Reference for Wrapper Contents **Program**" |
| 216-page guide (older edition) | 72 of 75 | 211 | `**<mark>191</mark>**` |
| 586-page guide | 70 of 396 | 93 | "Widget Server add_widget_analyzer" |
| 448-page guide | 63 of 335 | 84 | "Custom Flows evaluate_widget_callback" |
| 326-page guide | 28 of 231 | 28 | "Setting Up Widget Tester **WIDGET_PINMAP_FILE**" |
| 2,429-page guide | 12 of 446 | 19 | "Support for Gadget Language 2002, 2008 and 2019 24-62" |

Every sample of five per document (35 lines) is a page header or a page label.
The 2,429-page guide's are "chapter title, page label" footers (the rule reads
the label as the changing last word).

`eval_search.py` on the 146-question set, A against B:

| | hit@1 | hit@3 | hit@5 | hit@10 | MRR |
|---|---|---|---|---|---|
| A (`main`) | 73% | 90% | 93% | 94% | 0.817 |
| B (branch) | 74% | 89% | 93% | 94% | 0.820 |

Two questions moved, one rank each: f02 (a cell type, in the 498-page guide)
2 to 1; q05 (the physical package pin, answered in the 227-page guide, which the
change did not touch) 3 to 4, which is the shift in
the collection's statistics and the one hit@3 lost. No hit@5 was lost. The
acceptance rule was no hit@5 loss and at most two one-rank moves either way.

### Search: the current editions moved

`eval_search.py --compare` of the Part 1 index against the index with the ten
editions, 146 questions:

| | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|
| Part 1 (pages in place) | 72% | 89% | 92% | 0.808 |
| with the ten older editions | 72% | 88% | 92% | 0.805 |

**Eight questions changed rank though no older edition is searched by default.**
q113 3 to 6, q32 2 to 4, f20 2 to 4, q60 4 to 3, q80 1 to 2, f02 2 to 1,
f05 4 to 3, q78 8 to 6. In the default top ten of the 138 questions that do not
name an edition, **0 results are from an older edition**, so the cause cannot be
the results; it is the index. SQLite's BM25 takes its document frequencies and
average chunk length from the whole table, and the 6,689 added chunks change
every score. I have not isolated it by
rebuilding without the ten, so this is the likely cause, not a measured one. It
is a design question, not fixed: keeping the older editions in a table of their
own would keep the current ranking exactly as it was, and would cost a second
query for `document` + `version`.

### Version questions

20 new questions (`questions-versions-p2.jsonl`, v01 to v20), two per edition,
each asked with `document` and `version` of the older edition and answered by a
quote from a passage read in that edition: the 850-, 433- and 1,571-page
editions of T-2022.03, the 820-, 394- and 928-page editions of 2022.4, the
892- and 844-page guide at 2022.4 and 2025.2, and the command reference at
2022.4 and 2025.2. With the 8 for the guide with three editions:

| | n | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|---|
| the 20 new | 20 | 90% | 95% | 95% | 0.931 |
| all 28 version questions | 28 | 93% | 96% | 96% | 0.951 |
| all 166 | 166 | 74% | 89% | 92% | 0.820 |

18 of 20 rank first. v19 ("Which command adds widget or non-widget clocks to the
clock list?", the command reference at 2025.2) ranks 8: the question names no command, and
a reference of 2,227 entries has many that add things. As before a scoped
search tests the scoping more than the ranking.

### `compare_versions` on real editions

Called in-process through `mcp_server.tool_compare_versions` on the index above.

*Listing, the command reference at 2025.2 against 2026.2:* 1,319 entries against 1,295;
25 added, 1 removed, 1,294 in both. The 25 added are plausibly new in 2026.2
(commands and rules for a new test-access feature, a few variables);
two are not commands but section titles ("Widget Rules", "Ports with
Unconstrained Array Types in the Root Entity of a Child Block") and one
removed entry is `widget -shell`. I did not check each against a
release note, and the tool does not claim to be one.

*Five entries compared with `name`* (`add_widget_clocks`, `report_widget_clocks`,
`set_widget_mode`, `add_widget_chains`, `set_widget_options`, chosen before
looking at their diffs). Before the fix below, `set_widget_mode` showed 7 lines
only in 2025.2 and 7 only in 2026.2. One is a real change ("See the User's
Guide" became "Refer to"). The other six were a heading written `####` in one edition and
`######` in the other, three list items written `- setup` and `###### • setup`,
and the page footers. Since lines are keyed, not positioned, nothing was
invented: every difference is a line that is different in the stored text.
What is wrong is that the stored text differs where the manual does not.

*Fixed, with a test:* a heading level and a list marker are not compared in
prose (`diff_key`; test 25f fails without it). `set_widget_mode` falls to 3 and
3 lines, `report_widget_clocks` 30 and 29 to 24 and 23, `add_widget_chains` 10
and 11 to 7 and 8, `set_widget_options` 67 and 63 to 42 and 38,
`add_widget_clocks` 58 and 81 to 48 and 71.

*Not fixed, reported:* what remains is mostly conversion differences between
the two editions, not edits to the manual: the `Command Reference (...)` footer
lines of 2025.2 (above), a bare repeat of the command name in 2026.2's `set_widget_mode`,
and the same sentence split differently across lines. So the comparison of
the command reference at 2022.4 and 2025.2 against 2026.2 lists several lines per entry that
a reader would not call changes until the furniture of all three editions is
treated the same way. This is a design question (a furniture pass before
comparison, or one pass in the converter); I stopped.

*Prose, a 1,571-page and an 850-page guide at V-2023.12 (the old chunking) against
T-2022.03 (the new):* 1,920 headings against 1,846, 98 added and 24 removed (the
1,571-page guide); 998 against 967, 45 added and 14 removed (the 850-page one).
**Differing chunk boundaries
produce no false differences**, because for prose the listing is built from the
PDFs' bookmark outlines, not from the chunks: of the 98 added and 24 removed,
none is a title in the other edition's outline. The chunk headings, which do
differ much more (the 1,571-page guide: 252 of 406 headings of the new edition are not
headings of the old), are not used. The limit is the one `references/editions.md`
already states: prose compares headings only, never text, and I did not have a
way to check whether the 98 additions are all real; none of the 98 was read against the PDFs.

## Docling against the prose path (2026-11-28)

The question: can `convert_docling.py` alone take over the prose path
(`convert_manual.py --shape prose`, then `enrich_chunks.py`) under the rule a
new converter is held to, `check_corpus.py --strict` passes and search does not
regress? Five prose manuals, 2,274 pages: guides of 348, 286, 586, 896 and 158
pages (called below by their page counts). `pick_extractor.py` calls all five prose. Prose
only: Docling's headings managed 16 to 62% entity attribution on references
(`references/extractor-benchmark.md`), so no reference manual was converted.
Everything ran in a scratch copy of the two live collections
(copied whole: 31,951 and 29,315 files, byte counts equal to the source);
the live corpus was only read. An index built from the copy scores like
the live index on the 146 questions, with 0 rank changes, so the copy is
faithful. Each arm reconverted the five current editions in its own copy of
that, with the title, slug, version and `doc_id` of the live manifest, and
`extract_figures.py` and `ocr_figures.py` after. Questions on these manuals:
19 whose answer names a file (remapped to the new chunks by
`remap_answers.py`, all 19 1:1 for the `convert_manual.py` arm) and 9 that quote
the text; the quote answers that no longer match the new text were dropped in
the Docling arms (5 in each), as `eval_search.py` refuses them.

The live corpus's five conversions have no page numbers, so it as it is cannot
pass `--strict` (WARN `no-pages` on all five, plus `furniture` on 142 chunks of
the 286-page guide): the like-for-like arm is C, the current prose path run fresh.

| arm | `--strict` ok (of 5) | chunks | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|---|---|
| live conversions as they are | 0 (WARN on all five) | 1,443 | 74% (108) | 90% (131) | 93% (136) | 0.820 |
| C: `convert_manual.py --shape prose` + `enrich_chunks.py` | 5 | 712 | 75% (110) | 90% (131) | 93% (136) | 0.825 |
| A: `convert_docling.py`, default `--max-chars` (9,000) | 2 | 461 | 73% (107) | 88% (129) | 92% (134) | 0.813 |
| B: `convert_docling.py`, `--max-chars` set per manual to the live median chunk size | 2 | 2,004 | 69% (99) | 85% (122) | 90% (130) | 0.777 |

146 questions, the whole index each time (34 documents). B is scored on 144:
`remap_answers.py` could not place 9 of its file answers (the old section is cut
across three or more small ones), they were dropped rather than guessed, and
f08 and f17 were left with no answer; on those 144 the live index scores 74 / 90 /
93, MRR 0.818. Against the live index C
moves two questions (f01 2 to 1, f09 from a miss to 7), both in
the 348-page guide.

`--strict` in A and B. The 286-page and 896-page guides pass.
The 348-page and 586-page guides warn `breadcrumb-file-mismatch`
and `furniture`: that vendor's bookmark titles hold a U+2028 line separator (the
defect of test 11f), `convert_docling.py` wrote it into the breadcrumb, and the
count of chunks with it equals the count of findings exactly (A 56 and 87; B 645
and 452). `outline()` in `_common.py` now collapses it for both converters. With it,
`convert_docling.py` at its default size reconverted both manuals (219 s and
344 s) and `check_corpus.py --strict` exits 0: both ok, 0 warnings, breadcrumbs
100%, no U+2028 in either document. That run did not extract figures.
The 158-page guide warns `content-gap` (A 1, B 4): Docling does not write the
text drawn inside a figure (the labels in its Figure 16) or the running header
and footer, which the sampled pages' words count against it.

**The noise floor.** q113, a question in a manual no arm converted,
went from rank 3 to 2 in A and in B, with nothing in its documents changed:
adding or resizing chunks of five manuals shifts BM25 statistics for the whole
index (the ten older editions did the same, 8 of 146 questions moved). In C it
did not move. One or two rank changes are not evidence about a converter. On the
17 questions on the five manuals that every arm could score, hit@1 is 71% for
the live conversions, 71% for A, 35% for B and 76% for C (MRR 0.794, 0.773, 0.492, 0.832);
17 questions are few, and B's drop is as much chunk size as converter, since a
question's answer was written as a phrase from a small section and B cuts the
text at the live size where A cuts it far coarser.

**Text fidelity.** Counts over the five manuals, from the section files:

| | live | C | A (B has the same counts) |
|---|---|---|---|
| pipe-table rows | 5,176 | 5,176 | 48 |
| inline `code` spans | 7,486 | 7,486 | 10 |
| bold or italic spans | 8,962 | 8,845 | 98 |
| characters | 4,134,325 | 4,046,085 | 3,893,315 |
| `<!-- formula-not-decoded -->` | 0 | 0 | 7 |

C is 2.1% under the live conversions, which is mostly the page footer lines
`enrich_chunks.py` removes ("3-49 Edition 2026.2": 3 lines left in the
286-page guide, 262 in the live one). A is 5.8% under (B has more chunks, so more
breadcrumb lines, and a count of its own): a table becomes `parameter,
Description = ...` sentences with the grid gone, a listing of several lines
becomes one line, and commands and parameters lose their backticks. Every
heading is `###` in Docling's text, and a merged chunk is named for its first
piece. How much of the 5.8% is markup, furniture and figure labels was not
separated.

**Breadcrumbs.** The failure the Docling fix addressed (a later chunk taking
the title as its own heading) does not occur: 0 of 456 later chunks in A and 0 of
1,999 in B have the title as their heading (live 3 of 1,438; C 0 of 707).
The share of chunks `convert_docling.py` marks `anchored` rather than `page` is
5 to 16% per manual in A and 20 to 45% in B, so it depends on chunk size and is
not a constant of the converter. Chunks with an ancestor beyond the title: C
57, 44, 72, 57 and 32% against the live 50, 40, 77, 64 and 71%, a thinner
breadcrumb on the 158-page guide (the Docling arms give 41% and 71%); whether
the ancestors are right beyond the checker's TOC test was not compared.
Figures with no section: live 54 of 627, A 2, B 12, C 1.

**Time**, one manual at a time with nothing else heavy running. Docling:
2,405 s for the five (1.06 s a page) at the default size, 2,339 s at the matched
size; `convert_manual.py`: 1,499 s (0.66 s a page). The pilot above measured 0.65
to 0.57 s a page for Docling and 0.27 to 0.23 for the light path; why both are
slower here (machine load is the guess) was not investigated. Figures took 1,012
and 1,023 s in the two Docling arms.

**Caveats.** Five manuals and the 19 questions on them (28 with the quote-form
ones): one question is 0.7 points of hit@1 on the whole 146 and 6 on the 17 scorable
in every arm, so the whole-corpus differences between the live index, C and A are one to
three questions. No reference manual was converted. No answer-quality run
(`eval_answers.py`) was made, so nothing here says which text an agent answers
better from. The Docling arms never ran with the U+2028 fix: it was made after
the measurement, and only a strict check of two manuals was run with it (above);
Docling with the fix was not scored on search. C's chunks are not at the live size either (medians 5.9 to
7.1 KB against 1.1 to 6.2 KB), so a hit-rate difference between C and
the live conversions is not a chunk-size-free one. The raw outputs (the four copies, the
indexes, every `eval_search.py` and `check_corpus.py` result, the
scripts that drove it) were kept outside the repo and are not committed;
the report written with them has every table above and more.

## Full rebuild (2026-12-01)

The live corpus (34 documents from one vendor's manuals, in two collections)
was reconverted from its PDFs with the code at `9206dd9` (`main` after #28),
scored against the live index, and **not swapped in**. Recorded so that nobody
repeats it for nothing.

**What was run.** Staged beside the corpus, never in it: every document with
the decisions its old manifest recorded (title, `doc_id`, version and "and
later", shape, command level) in one `--titles` file, and with its old slug.
`convert_manual.py` for every document (prose with `--shape prose`, the seven
command references with `--shape reference --command-level N`), then
`update_corpus.py` for `enrich_chunks.py`, `extract_figures.py`,
`ocr_figures.py` (Tesseract's English data was installed, so OCR ran),
`build_index.py`, `check_corpus.py --strict`, and the index candidate with its
smoke test. Scored with `eval_search.py` on the 146-question set before and
after, and compared with `--compare`.

**Decisions taken from the old manifests, and where the code differs.** The old
manifests carry no `shape`, `command_level` or `converter` (only
`extractor: docling` on three documents), so those were inferred. Shape: the
seven documents the old index holds entities for are command references
(1,319, 1,289, 8,278, 940, 1,334, 452 and 202 commands); the rest are prose.
Command level: `pick_extractor.py`'s (3, 3, 3, 3, 1, 2, 3). The entity counts of
the new documents match the old index, except the largest reference (1,322
against 1,319). Differences from what the code does on its own: one 448-page
prose guide is "mixed" to `pick_extractor.py` (a hold) and was kept prose, as it
was; three prose guides (1,413, 779 and 173 pages) were made with Docling
before and were converted with `convert_manual.py`, the default. One 455-page
prose guide failed `--strict` under `convert_manual.py`
(`ancestor-contradicts-pages`, one chunk) and was redone with
`convert_docling.py`, the documented fallback (12 minutes); it passes.
`update_corpus.py --titles` cannot set a slug (it comes from the PDF's
filename, so 12 of the 34 documents would have been named differently), so the
converter commands it prints were run by hand with `--slug`, and
`update_corpus.py` ran the rest.

**Timings.** The converters ran in six parallel streams on a 32-core machine,
up to 11 processes at once, each using every core: about 2.5 hours wall for the
34 `convert_manual.py` runs (a document of about 1,000 pages took 40 to 55
minutes in that company; the pilot above measured 0.27 to 0.23 s a page for the
light path run alone). Figure extraction took 1,367 s for the 6,414-page
reference alone; the rest of `update_corpus.py` about 1 h 20 min, and 8 min for
the rerun after the Docling fallback. Scoring takes under a minute.

**Strict check.** Before: 0 FAIL, 40 WARN (`no-pages` on 23 documents,
`furniture` on 9, `empty-chunk` on 4, `entity-rarely-named` on 2,
`entity-heading-mismatch` on 2). After: 0 FAIL, 5 WARN: `furniture` on a
2,935-page command reference (3 chunks) and a 2,429-page prose guide (17,
standalone "Feedback" lines), `entity-heading-mismatch` on two command
references (3,202 and 6,414 pages, one each), `figure-outside-section` on a
1,024-page prose guide (2).

**Answers had to be remapped.** Section files are named by position, so 91
answers pointed at files or phrases that were gone. `remap_answers.py` (old
sections kept beside the new ones): 74 answers 1:1, 5 split 1:n, 2 unresolved,
157 unchanged. Ten quote answers on the three Docling-built guides matched no
section because the old text was Docling's and the new one keeps backticks,
underscores and curly quotes; their quote strings were rewritten to the new
text. Every other remapped answer was then checked: the old section's first
heading must be a heading of the new section (76 of 81 were), and for the 17
figure questions the figure's page and position must land in the mapped section
(`figures.json`). That found two wrong remaps that a score without the check
had counted as search losses: q31 (the old section was split; the transcript
the question asks for is in the section before the one the tool picked, so both
are answers now) and f19 (the screenshot attaches, by context, to a section the
tool found nothing near). Without those two corrections the rebuild scored
72/87/89 and MRR 0.799; the table below has them. The remapped question file is
not in this repo.

**Result** (146 questions; counts are questions):

| | hit@1 | hit@3 | hit@5 | hit@10 | MRR |
|---|---|---|---|---|---|
| live index (built 2026-11-10) | 108 (74%) | 131 (90%) | 136 (93%) | 137 | 0.820 |
| rebuild, remapped answers | 107 (73%) | 129 (88%) | 132 (90%) | 140 | 0.813 |
| arm X: the live conversions, indexed by `build_search_db.py` at `9206dd9` | 108 (74%) | 131 (90%) | 136 (93%) | 137 | 0.820 |

Per kind, hit@1 / hit@5 / MRR, live index then rebuild: concept 73% / 96% /
0.819, then 71% / 93% / 0.806; figure 61% / 91% / 0.748, then 61% / 83% / 0.722;
identifier 85% / 100% / 0.920, then 85% / 98% / 0.910; paraphrase 55% / 73% /
0.615, then 55% / 73% / 0.643; version 100% / 100% / 1.000 both. Arm X had no
rank change at all against the live index (0 of 146): today's index and server
code alone change nothing.

**Questions that moved** (rank before to after, "-" is outside the top 10; 29
of 146). Lost at hit@5: q05 3 to 6, q14 1 to -, f05 5 to 7, f12 2 to 6, q103 5
to 7, q113 3 to 6. Gained: q25 - to 3, q72 - to 1. The others stayed in the top
10: q09 1 to 3, q32 2 to 4, q53 2 to 5, q60 4 to 2, q75 4 to 1, q80 1 to 2, f01
2 to 3, f09 - to 9, f15 1 to 2, f19 2 to 1, f20 1 to 4, f22 - to 10, f23 2 to 1,
q109 1 to 2, q11 2 to 1, q15 2 to 1, q74 2 to 1, q97 1 to 2, q03 1 to 2, q26 4
to 2, q78 9 to 7.

**Which are noise.** q05, q103 and one half of f12 have their answers in a
227-page prose guide whose text did not change (81 chunks to 82, the sections
nearly identical), so they moved with the collection's statistics, not with the
conversion. q113 (a 976-page prose guide, 765 chunks to 290), f05 (730 pages,
549 to 218), q14 (498 pages, 518 to 128) and the other half of f12 (211 pages,
64 to 47) are in documents that were cut differently: those are the real
losses.

**Cause.** The live conversions were cut finer than this code cuts the same
PDFs. Over the 34 documents 26,491 chunks became 20,368 (figures, 5,017, and
their links are unchanged). The prose guides of one of the two collections and
the largest command reference lost most (a 1,024-page guide 1,161 to 393, a
780-page guide 765 to 269, the 6,414-page reference 4,511 to 2,338), with two
small guides (158 pages 76 to 34, 90 pages 47 to 18); the other command
references and most of the larger prose guides of the other collection lost 0 to 20%.
The three Docling-built guides grew (779 pages 158 to 233, 173 pages 36 to 62,
1,413 pages 286 to 440) and the questions on them did not lose. This is the
"Prose chunk size" finding above, compounded over about 13 documents. The chunk
size was not changed here: that is a code change with its own measurement.

**Per document**, kind and size, chunks before and after, figures, and the
strict status (`WARN` before is mostly "no chunk carries a page number"):

| kind | pages | chunks before | chunks after | figures | strict before | strict after |
|---|---:|---:|---:|---:|---|---|
| command reference | 6,414 | 4,511 | 2,338 | 513 | WARN | WARN |
| command reference | 3,776 | 8,656 | 8,654 | 0 | ok | ok |
| command reference | 3,202 | 1,645 | 1,534 | 0 | WARN | WARN |
| command reference | 2,935 | 1,781 | 1,503 | 0 | WARN | WARN |
| command reference | 911 | 1,047 | 1,012 | 0 | ok | ok |
| command reference | 457 | 478 | 476 | 74 | ok | ok |
| command reference | 189 | 242 | 228 | 0 | ok | ok |
| prose guide | 2,429 | 446 | 376 | 263 | WARN | WARN |
| prose guide | 1,648 | 456 | 440 | 517 | WARN | ok |
| prose guide (Docling before) | 1,413 | 286 | 440 | 543 | ok | ok |
| prose guide | 1,168 | 402 | 384 | 548 | WARN | ok |
| prose guide | 1,024 | 1,161 | 393 | 349 | WARN | WARN |
| prose guide | 976 | 765 | 290 | 151 | WARN | ok |
| prose guide | 896 | 317 | 263 | 225 | WARN | ok |
| prose guide | 780 | 765 | 269 | 348 | WARN | ok |
| prose guide (Docling before) | 779 | 158 | 233 | 213 | ok | ok |
| prose guide | 730 | 549 | 218 | 69 | WARN | ok |
| prose guide | 586 | 396 | 160 | 165 | WARN | ok |
| prose guide | 498 | 518 | 128 | 24 | WARN | ok |
| prose guide | 478 | 96 | 90 | 120 | WARN | ok |
| prose guide (Docling fallback) | 455 | 129 | 92 | 113 | WARN | ok |
| prose guide | 448 | 335 | 135 | 73 | WARN | ok |
| prose guide | 348 | 362 | 125 | 101 | WARN | ok |
| prose guide | 326 | 231 | 92 | 159 | WARN | ok |
| prose guide | 286 | 292 | 103 | 85 | WARN | ok |
| prose guide | 227 | 81 | 82 | 44 | WARN | ok |
| prose guide | 216 | 75 | 72 | 41 | WARN | ok |
| prose guide | 211 | 64 | 47 | 87 | WARN | ok |
| prose guide | 200 | 79 | 68 | 47 | WARN | ok |
| prose guide (Docling before) | 173 | 36 | 62 | 23 | ok | ok |
| prose guide | 158 | 76 | 34 | 51 | WARN | ok |
| prose guide | 90 | 47 | 18 | 37 | WARN | ok |
| prose guide | 21 | 5 | 5 | 34 | WARN | ok |
| prose guide | 10 | 4 | 4 | 0 | ok | ok |
| **34 documents** | 34,458 | 26,491 | 20,368 | 5,017 | | |

**Decision (the planner, 2026-12-01).** The rebuild missed the bar set before the
run (hit@5 at most 1 question lower, MRR at most 0.01 lower; it was 4 lower). It
was not swapped in. The live corpus keeps its conversions; its index was rebuilt
with `build_search_db.py` at `9206dd9` (same score, current server, `STATUS.md`
written), and its obsolete `scripts/`, `mcp-server/` and `.rebuild-backup/`
folders were removed after a full backup. The ten older editions listed in
`superseded.json` were not converted either: the BM25 effect of more editions is
the user's decision under "Known issues" in `HANDOVER.md`, so
the older-edition question set (20 questions) could not be scored on either
side. It becomes scorable if the user adds them. What would change the
verdict: a prose chunker that cuts as fine as the old one, measured the same
way.

## Pages in place on the live corpus (2026-12-14)

`backfill_pages.py` had been measured on a work copy ("Page numbers in place",
above) and never run on the live corpus, whose 23 documents converted before
pages existed still cited none. It was run there on 2026-12-14 with the code
at `ec3b687`, with the user's go-ahead.

**What was run.** On a copy of the corpus first: `backfill_pages.py` over the
corpus root, then `extract_figures.py` and `ocr_figures.py` with `--only` for
the 23 documents it changed, `build_index.py` per collection,
`build_search_db.py`, `eval_search.py` against the live index's run
(`--compare`), `check_corpus.py` and `mcp_smoke_test.py`. Then the files that
differed were copied into the live corpus (the old ones kept outside it), and
`build_search_db.py` built the live index, which refreshed the server copy and
STATUS.md. Not timed.

**What changed on disk.** 23 `manifest.json` (compared key by key with the
old ones: only `page_start`, `page_end`, `pages_from`, `page_end_from` and the
`pages_backfill` record differ), 21 `figures.json` (two documents' figures
were tied the same way as before), the two collections' `docs/README.md`, the
23 manifest backups the script writes, the index, the server copy and
STATUS.md. No section file, `full.md` or figure crop changed, and no crop was
added or removed.

**Placement**, 7,647 chunks in 23 documents: 7,422 matched, 36 with the end
taken from the next chunk, 59 bounded, 130 from a neighbour (flagged
`pages_from`), 0 unplaced. The work copy in November gave 132 from a
neighbour and 57 bounded.

**Figures**, 3,651 in the 23 documents: tied to a section 3,178 (87.0%)
before, 3,562 (97.6%) after, the same counts as on the work copy. OCR text
was carried over for all 2,822 figures that had it; none was read again.

**Search** (146 questions; counts are questions):

| | hit@1 | hit@3 | hit@5 | hit@10 | MRR |
|---|---|---|---|---|---|
| live index before (built 2026-12-01) | 108 (74%) | 131 (90%) | 136 (93%) | 137 | 0.820 |
| pages in place | 107 (73%) | 131 (90%) | 136 (93%) | 137 | 0.817 |

One question moved: f15, a figure question, from rank 1 to 2, the same move
as on the work copy (where the cause was the figures: more of them tied to
sections, and a figure's text is searched with its section; not looked into
again here). Every other kind scored the same. The index built in the live corpus scored the same as the copy's,
with no rank change between them. **This is the baseline now.**

**Checks.** `check_corpus.py` on the copy: 0 failing, 31 warnings over the 34
documents (40 before: `no-pages` on 23 documents is gone, and
`figure-outside-section`, which cannot run without pages, now reports).
STATUS.md, which runs the checker with `--no-pdf`, counts 30. The smoke
test passed against the copy and against the live index with its server copy.
A `search_docs` call restricted to one of the 23 documents returned results
citing page ranges.

## Caveats

- Small: 76 questions, 57 text and 19 figure, so one question moves a text
  score 1.75 points and a figure score 5.
- Every question was written by someone who had just read its answer, which
  flatters lexical search. `paraphrase` measures that bias; `real` questions are
  the only ones free of it.
- First search only. An agent that reads results and searches again does better
  than hit@5 says.
