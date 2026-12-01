# Dataset quality plan

Written 2026-11-12 from `main` at `1fa341f` and a read-only pass over the
live corpus. `HANDOVER.md` says how to work here; this file is the order of
work. Delete a line when it is done, and the file when it is empty. It carries
forward the open parts of `IMPROVEMENT-PLAN.md` (D2, D3, D5 and phase E); delete
that file in the same pull request that adds this one.

## Where the dataset stands (measured 2026-11-12)

34 documents, 34,458 pages, 26,491 chunks, 13,814 entities, 5,017 figures.
`check_corpus.py`: 0 FAIL, 40 WARN. `eval_search.py` on the 76 questions:

| kind | n | hit@1 | hit@3 | hit@5 | MRR |
|---|---|---|---|---|---|
| identifier | 26 | 81% | 100% | 100% | 0.897 |
| concept | 20 | 70% | 90% | 90% | 0.800 |
| paraphrase | 11 | 45% | 64% | 73% | 0.538 |
| figure | 19 | 63% | 89% | 95% | 0.774 |
| all | 76 | 68% | 89% | 92% | 0.789 |

Six questions miss the top five (q01, q04, q25, q30, q34, f09); eighteen sit at
rank 2 to 5 (q05, q11, q15, q26, q27, q32, q35, q45, q46, q52, q53, q57, f01,
f02, f05, f06, f12, f19).

The gaps, largest first:

| gap | size today | target | how it is counted |
|---|---|---|---|
| Documents with no test question | 10 of 34, holding 12,364 chunks (47% of the index): the 8 manuals of one tool family and two older editions of one prose guide | 0 current documents without questions | questions per slug |
| Real questions | 0; the call log file does not exist yet (switched on 2026-11-10) | first triage from 2026-11-24 | `triage_log.py --summary` |
| Answer-level score | never run | one live run recorded | `eval_answers.py` |
| Chunks with no page number | 7,647 chunks in 23 documents (14,199 pages); **0 in the work copy since `backfill_pages.py`** (the live corpus still has them) | 0 | checker `pages` |
| Page furniture left in chunks | 4,088 chunks (15%); 3,070 in the 6,414-page command reference, 357 in a 498-page guide, 335 in a 976-page guide, 142 + 73 in two editions of one prose guide, 88 in a 478-page guide, 17 in a 2,429-page guide, 3 each in a 1,168-page guide and the 2,935-page command reference | under 50 | checker `furniture` |
| The 6,414-page reference's entries | 66% of owned chunks name their owner; 104 chunks headed by another command; 1,171 chunks under 200 characters; 23 empty | 90% or more named; 0 mismatches; 0 empty | checker `entities`, `empty-chunk` |
| Empty chunks elsewhere | 12 (a 780-page guide 2, a 1,024-page guide 5, a 326-page guide 5) | 0 | checker `empty-chunk` |
| Figures tied to no section | 594 of 5,017 (12%); worst: a 457-page rules reference 34% tied, a 455-page guide 56%, a 158-page guide 67%, a 1,648-page guide 68%, a 478-page guide 70%, a 2,429-page guide 75% | under 8% | checker `figures_attached` |
| Older editions not converted | 10 PDFs, about 17,000 pages (the entries of the two `superseded.json` files) | converted, or left out on purpose | `update_corpus.py --dry-run` |
| PDF words found in chunks | 93% to 100%; lowest a 211-page guide, 93% | explain every document under 95% | checker `content` |

## What to expect

These are estimates, not measurements. Replace each with the number once taken.

- **hit@5 on the 76 will barely move: 92% to 92–95%.** Four of the six misses
  are vocabulary gaps (q04 and q30 name a quantity by one word where the manual
  uses another), one is a slide deck in five chunks, one is a waveform OCR
  reads badly. Cleaning chunks does not close a vocabulary gap, and embeddings
  were measured and rejected.
- **hit@1 is where cleanup can show: 68% to roughly 70–75%** (2 to 5 of the 18
  near-misses). Nine questions answer from the 6,414-page command reference, the
  document with the most furniture and mislabelled fragments; the
  `--ident-index` flag exists for identifier questions at rank 2 and 3.
- **The honest headline will probably drop first.** Half the index has never
  been scored. The three Docling guides have chunks of about 8,700 characters
  spanning a median of six pages; expect them to find the section but rank and
  cost worse. The 3,776-page message reference (8,656 small message chunks)
  should score near 100% on identifiers. A corpus-wide number comes from phase
  1, not from a guess.
- **The structural numbers are the sure gains:** pages on 71% of chunks to
  100%, furniture 15% to under 0.2%, warnings 40 to under 10.

## Rules for every phase

- The live corpus is read-only. Work on a copy (outside the repo), build
  indexes with `--out` into scratch, and never write into the corpus. Bringing
  the live corpus up to date is a separate step that needs the user's go-ahead
  each time, done as on 2026-11-09: backup, candidate, smoke test,
  `eval_search.py --compare`, swap.
- A reconversion is a retrieval change: `check_corpus.py --strict` on the
  document and `eval_search.py --compare` before and after, and read every
  question whose rank moved.
- Changing a default (a search flag, the prose converter) is the user's
  decision. Report the numbers and stop.
- Write each result into `references/retrieval-measurement.md`. Never write a
  number that was not measured.
- Repo changes go on a branch with a pull request, a test with each fix.

## Phase 4: repair the prose manuals

Steps 1 to 3 are done and measured in `references/retrieval-measurement.md`
(furniture 4,088 to 23 chunks; the 12 empty chunks of the 780-, 1,024- and
326-page guides go when those are converted again). The pilot was redone after
the chunk-size fix (`pack_small`) with three arms: the fixed `convert_manual.py`,
Docling (crashed on the 780-page guide), and an in-place page backfill
prototype (not repo code). The converter choice, and whether backfill becomes
repo code, is the user's.

4. Done in the work copy (`references/retrieval-measurement.md`, "Page numbers in
   place"): the 23 documents have pages from `scripts/backfill_pages.py`, 132 of
   7,647 flagged as taken from a neighbour; figures tied 87.0% to 97.6%; no text
   question moved. The 158-page guide (84%) and the 2,429-page guide (87%) are
   still under the 92% target. The live corpus gets this when the user says so.
5. The 211-page guide at 93% content: list the sampled pages whose words are
   missing and say whether it is the PDF's text layer or dropped text (the
   same reading was done for the 227- and 1,168-page guides: furniture and
   text-layer artefacts, none dropped).

## Phase 5: completeness of editions

Done in the work copy 2026-11-13 (`references/retrieval-measurement.md`, "The
ten older editions"): the ten converted with `convert_manual.py`, 20 version
questions added (2 per edition, 90% at rank 1), `compare_versions` run on the
command reference at 2025.2 against 2026.2 and on two prose pairs. What is
left: the strict FAIL of the 2022.4 edition of the command reference, the page
furniture of the older reference editions, and whether older editions belong in
the same BM25 table as the current ones. None of this is in the live corpus.

## Phase 6: real use (needs the user)

- From 2026-11-24: `triage_log.py --log ~/.pdf-to-rag/calls.jsonl`. The file
  did not exist on 2026-11-12; if it still does not after the corpus has been
  used from VS Code, check that the server is the one writing it before
  assuming no use. Add the `real` questions and rescore.
- `eval_answers.py --dry-run`, then `--limit 5 --bare`. It spends tokens: ask
  first. Record tokens, cost and the three grades.

## Order and stops

Phases 1 and 2 need nothing from the user and come first: every later phase is
judged on phase 1's questions. Phase 3 follows. Phase 4 stops at step 3 for the
converter decision; phase 5 waits on it. Every swap into the live corpus stops
for a go-ahead.
