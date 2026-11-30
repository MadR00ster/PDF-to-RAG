#!/usr/bin/env python3
"""Pre-flight: inspect a PDF and recommend how to convert it.

Every signal here is read from the PDF itself in a second or two, before any
extraction runs, so a corpus can be triaged up front instead of discovered the
hard way. Measurements behind the thresholds are in
references/extractor-benchmark.md.

What it decides, and how confidently:

  * Which converter -- from document shape. Well evidenced: prose and reference
    documents scored oppositely on the benchmark, by wide margins. Prose goes
    to convert_manual.py --shape prose, then enrich_chunks.py (measured
    2026-11-28, references/retrieval-measurement.md, "Docling against the prose
    path"); convert_docling.py is the fallback for a document that fails
    check_corpus.py --strict on that path.
  * For a prose document, how much of convert_docling.py's result would be
    trustworthy -- from bookmark density and how often two sections start on
    one page. Directional, fitted to seven slices of Docling output; treat as a
    band, not a number. It does not describe the light path.

It does not open the extractor or guess at content. When a signal is missing
(no bookmarks, no text layer) it says so rather than recommending anyway.

Usage:
  python scripts/pick_extractor.py corpus/*.pdf
  python scripts/pick_extractor.py manual.pdf --verbose
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

try:
    import pymupdf as fitz
except ImportError:  # older wheels
    try:
        import fitz
    except ImportError:
        sys.exit("Missing dependency. Run: pip install -r scripts/requirements.txt")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import detect_shape, looks_like_entry, pick_command_level, utf8_console  # noqa: E402,F401

utf8_console()

# Seconds a page on the prose path (convert_manual.py, then enrich_chunks.py).
# Measured 2026-11-28 on five prose manuals: 1,499 s for the lot, 0.66 s a page
# (convert_docling.py: 1.06). references/retrieval-measurement.md, "Docling
# against the prose path".
PROSE_SECONDS_PER_PAGE = 0.66


def anchoring_band(density: float) -> tuple[str, str]:
    """How many chunks convert_docling.py anchors to a bookmark, by bookmark
    density (references/extractor-benchmark.md). Docling only: the light path
    takes its breadcrumbs from enrich_chunks.py and was not measured this way."""
    if density < 0.5:
        return "low", "~15-25% of chunks anchor; most ancestors come from the fallback"
    if density < 1.0:
        return "moderate", "~50% anchor"
    return "high", "~60-88% anchor"


def fallback_band(multi_share: float) -> tuple[str, str]:
    """How often convert_docling.py's page-position fallback ancestor is right,
    by how many pages start two sections (references/extractor-benchmark.md).
    Docling only."""
    if multi_share < 0.10:
        return "strong", "~91-99% correct"
    if multi_share < 0.40:
        return "good", "~82-93% correct"
    return "weak", "~66-85% correct -- prefer not to lean on it"


def has_text_layer(doc, sample: int = 10) -> tuple[bool, int]:
    pages = range(0, doc.page_count, max(1, doc.page_count // sample))
    counts = []
    for i in list(pages)[:sample]:
        try:
            counts.append(len(doc[i].get_text().strip()))
        except Exception:
            counts.append(0)
    avg = sum(counts) // max(len(counts), 1)
    return avg >= 100, avg


def assess(doc) -> dict:
    """The verdict report() prints, as data, for a caller that acts on it
    (update_corpus.py): `verdict` is "no-text", "no-toc", "prose", "reference"
    or "mixed"; `converter` is the script named for it, or None where this
    names none (prose: convert_manual.py, whose `--shape prose` the caller
    adds); `picked` is the level rebuild_reference.py would take for a
    reference or mixed document, beside `level`, the one found here."""
    toc = doc.get_toc()
    pages = doc.page_count
    text_ok, avg_chars = has_text_layer(doc)
    a = {"toc": toc, "pages": pages, "text_ok": text_ok, "avg_chars": avg_chars, "verdict": None,
         "why": None, "level": None, "picked": None, "converter": None}
    if not text_ok:
        a["verdict"] = "no-text"
    elif not toc:
        a["verdict"] = "no-toc"
    else:
        a["verdict"], a["why"], a["level"] = detect_shape(toc, pages)
        if a["verdict"] in ("reference", "mixed"):
            # rebuild_reference.py picks its own level, by a different test; where
            # it would take none, or another one, it converts without a word.
            a["picked"] = pick_command_level(toc)
        a["converter"] = {"reference": "rebuild_reference.py", "prose": "convert_manual.py"}.get(a["verdict"])
    return a


def report(path: Path, verbose: bool) -> None:
    try:
        doc = fitz.open(path)
    except Exception as exc:
        print(f"{path.name}: cannot open ({exc})")
        return

    a = assess(doc)
    toc, pages, text_ok, avg_chars = a["toc"], a["pages"], a["text_ok"], a["avg_chars"]

    # Benchmark slices are all named slice.pdf; show the parent when
    # the basename alone would not identify the file.
    label = f"{path.parent.name}/{path.name}" if path.name == "slice.pdf" else path.name
    print(f"\n{label}")
    print(f"  {pages:,} pages · {len(toc):,} TOC entries · "
          f"{len(set(l for l, _, _ in toc)) if toc else 0} levels · "
          f"{'text layer ok' if text_ok else f'NO TEXT LAYER (~{avg_chars} chars/page)'}")

    if a["verdict"] == "no-text":
        print("  => Scanned or image-only. OCR first; neither extractor produces")
        print("     anything useful until there is a text layer.")
        doc.close()
        return

    if a["verdict"] == "no-toc":
        print("  => No bookmark outline. TOC verification is unavailable, so")
        print("     breadcrumbs cannot be confirmed by any path here. Both prose")
        print("     converters still give page numbers; treat every ancestor as")
        print("     unverified, and consider deriving structure from the printed")
        print("     contents pages.")
        doc.close()
        return

    shape, why, level = a["verdict"], a["why"], a["level"]
    density = len(toc) / max(pages, 1)
    starts = Counter(p for _, _, p in toc)
    multi = sum(1 for _p, c in starts.items() if c >= 2)
    multi_share = multi / max(len(starts), 1)

    print(f"  shape: {shape:10s} ({why})")

    if shape in ("reference", "mixed"):
        picked = a["picked"]
        if picked is None:
            print("  !! rebuild_reference.py would attribute nothing here: it takes no TOC "
                  f"level for commands. Pass --command-level {level}.")
        elif picked != level:
            print(f"  !! rebuild_reference.py would take L{picked} for commands, where this "
                  f"check found entries at L{level}. Check which is right; pass "
                  "--command-level if needed.")

    if shape == "mixed":
        print("  => Mixed: a prose manual with a substantial entry section.")
        print("     Inspect before converting. If the entries sit in their own")
        print("     chapters, convert those with rebuild_reference.py and the rest")
        print("     as prose, rather than forcing one path over the whole document.")
        print("     Or convert_manual.py --shape reference --prose-outside-entries, which")
        print("     attributes only the titles that look like commands (measure before relying on it).")
        doc.close()
        return

    if shape == "reference":
        print("  => rebuild_reference.py")
        print("     Measured 99-100% entity attribution; anything derived from a")
        print("     structure model's headings managed 16-62% on the same documents.")
    else:
        a_band, a_note = anchoring_band(density)
        f_band, f_note = fallback_band(multi_share)
        print("  => convert_manual.py --shape prose, then enrich_chunks.py")
        est = pages * PROSE_SECONDS_PER_PAGE
        print(f"     est. {est / 60:.0f} min at ~{PROSE_SECONDS_PER_PAGE}s/page")
        print("     Fallback: if check_corpus.py --strict fails on the result, convert_docling.py")
        print("     (pip install docling). If converted with it:")
        print(f"       bookmark density: {density:.2f}/page -> anchoring {a_band} ({a_note})")
        print(f"       pages starting 2+ sections: {multi_share * 100:.0f}% -> fallback {f_band} ({f_note})"
              f"{'  (mark fallback ancestors clearly -- most chunks use them)' if a_band == 'low' else ''}")

    if verbose:
        lv = Counter(l for l, _, _ in toc)
        print(f"     TOC levels: {dict(sorted(lv.items()))}")
        print(f"     producer: {doc.metadata.get('producer') or '?'}")
    doc.close()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdfs", nargs="+", type=Path)
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    files = [p for p in args.pdfs if p.is_file()]
    if not files:
        print("No readable PDFs given.", file=sys.stderr)
        return 1
    for p in files:
        report(p, args.verbose)
    print(f"\n{len(files)} PDF(s). Thresholds come from seven slices across five PDF")
    print("producers -- see references/extractor-benchmark.md. Check a sample of your")
    print("own corpus rather than trusting the bands wholesale.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
