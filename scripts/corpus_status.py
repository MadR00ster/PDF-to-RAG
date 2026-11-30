#!/usr/bin/env python3
"""
Write STATUS.md at a corpus root: what the corpus holds and whether it is
healthy, readable without running anything.

  python scripts/corpus_status.py my-corpus
  python scripts/corpus_status.py my-corpus --pdf                    # sample PDF content too
  python scripts/corpus_status.py my-corpus --eval-result run.json   # add scores from eval_search.py --json

Everything on the page is derived from the corpus; nothing is typed by hand.
For each collection, one row per document (version, current or superseded,
converter, chunks, share of chunks with pages, figures, check status); what is
waiting (PDFs in new_docs/, PDFs set aside in superseded.json, PDFs no
document accounts for); the search index (when built, from which code, which
search flags) and whether it is stale; and what check_corpus.py found.

The page is read on other machines, so it holds relative paths only, and is
sorted throughout: two runs on an unchanged corpus write the same bytes apart
from the "Generated" line. It is the only file this writes, through a temp
file in the same folder and a rename.

--pdf passes the content check to check_corpus.py (default: --no-pdf, so the
page is quick). Scores appear only with --eval-result, the file eval_search.py
--json writes: they go stale, and depend on the questions asked.

update_corpus.py runs this as its last step, and build_search_db.py runs it
after writing the index the corpus serves; neither runs it for a scratch build.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import editions  # noqa: E402
from _common import scripts_commit, utf8_console  # noqa: E402

STATUS_NAME = "STATUS.md"
INDEX_NAME = "mcp-index.sqlite3"     # build_search_db.DEFAULT_DB_NAME; not imported, so that script may call this one
EXAMPLES = 2
MAX_LISTED = 20
FLAGS = (("ident_index", "identifier index"), ("body_without_breadcrumb", "body without breadcrumb"),
         ("figure_text", "figure text"))


def pct(x) -> str:
    return "-" if x is None else f"{x:.0%}"


def cell(text) -> str:
    """Text that sits safely in a table cell."""
    return " ".join(str(text if text is not None else "").split()).replace("|", "\\|")


# ------------------------------------------------------------------ checker

def run_checker(root: Path, pdf: bool) -> tuple[dict | None, str]:
    """(check_corpus.py's JSON report, or None, and why not).

    A subprocess: the checker has no function that returns its findings, and
    it imports nothing from scripts/ on purpose, so it is run as it is run
    from a shell."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "check.json"
        cmd = [sys.executable, str(HERE / "check_corpus.py"), str(root), "--json", str(out)]
        if not pdf:
            cmd.append("--no-pdf")
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                               env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        except OSError as exc:
            return None, f"check_corpus.py could not be run ({exc.__class__.__name__})"
        if not out.is_file():
            tail = [ln for ln in (r.stdout + r.stderr).splitlines() if ln.strip()]
            return None, f"check_corpus.py wrote no report (exit {r.returncode}): {tail[-1][:160] if tail else 'no output'}"
        try:
            return json.loads(out.read_text(encoding="utf-8")), ""
        except ValueError:
            return None, "check_corpus.py's report was not JSON"


# -------------------------------------------------------------------- index

def read_index(db: Path) -> dict:
    """What the index says about itself: {"meta": {...}, "documents": {(collection_dir, slug)}}, or
    {"error": why}."""
    try:
        with contextlib.closing(sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True)) as con:
            meta = dict(con.execute("SELECT key, value FROM meta"))
            held = {(r[0], r[1]) for r in con.execute("SELECT collection_dir, slug FROM documents")}
    except sqlite3.Error as exc:
        return {"error": f"it cannot be read ({str(exc)[:100]})"}
    return {"meta": meta, "documents": held}


def index_collection_name(root: Path, collection: Path) -> str:
    """How the index's documents table names a collection: "." for a root
    that is one itself, the folder name otherwise."""
    return "." if collection == root else collection.name


# ------------------------------------------------------------------ gathering

def pending(collection: Path, manifests: dict[str, dict]) -> dict:
    """What waits in one collection, by the rules editions.py and
    check_corpus.py already use."""
    accounted = {str(m.get("source_pdf")) for m in manifests.values()}
    set_aside, unreadable = [], False
    sup = collection / "superseded.json"
    if sup.is_file():
        try:
            entries = json.loads(sup.read_text(encoding="utf-8-sig"))
            if not isinstance(entries, list):
                raise ValueError("not a list")
        except (OSError, ValueError):
            entries, unreadable = [], True
        for e in entries:
            if isinstance(e, dict) and e.get("file"):
                accounted.add(str(e["file"]))
                if str(e["file"]) not in {str(m.get("source_pdf")) for m in manifests.values()}:
                    set_aside.append((str(e["file"]), str(e.get("superseded_by") or "?")))
    return {
        "inbox": sorted(p.name for p in editions.inbox_pdfs(collection)),
        "set_aside": sorted(set_aside),
        "superseded_unreadable": unreadable,
        "unaccounted": sorted(p.relative_to(collection).as_posix()
                              for p in editions.filed_pdfs(collection) if p.name not in accounted),
    }


def gather(root: Path, report: dict | None) -> list[dict]:
    """One dict per collection: its documents, what waits, what the edition
    rules say."""
    by_doc: dict[tuple[str, str], dict] = {}
    if report:
        for d in report.get("documents", []):
            by_doc[(d.get("collection"), d.get("folder"))] = d
    collections = sorted(set(editions.collections_under(root)) | set(editions.waiting_collections(root)))
    out = []
    for c in collections:
        manifests = editions.load_manifests(c)
        notes = []
        try:
            pins = editions.load_pins(c)
        except ValueError:
            pins = {}
            notes.append(f"{editions.PINS_FILE} is unreadable or malformed, so no pin is applied")
        docs = [{"slug": slug, "doc_id": m.get("doc_id") or slug, "version": m.get("version"),
                 "version_and_later": m.get("version_and_later") is True}
                for slug, m in manifests.items()]
        notes += editions.resolve_editions(docs, pins)
        flags = {d["slug"]: d for d in docs}
        rows = []
        for slug, m in sorted(manifests.items()):
            checked = by_doc.get((c.name, slug))
            mt = (checked or {}).get("metrics", {})
            figures = mt.get("figures")
            share = mt.get("figures_attached")
            conv = m.get("converter")
            conv = conv.get("script") if isinstance(conv, dict) else None
            sections = m.get("sections")
            rows.append({
                "slug": slug,
                "title": m.get("title") or slug,
                "version": editions.display_version(m.get("version"), flags[slug]["version_and_later"])
                if m.get("version") else "-",
                "current": flags[slug].get("is_current", True),
                "converter": str(conv or "unknown").removesuffix(".py"),
                "chunks": mt.get("chunks", len(sections) if isinstance(sections, list) else None),
                "pages": mt.get("pages"),
                "figures": figures,
                "unattached": None if not figures or share is None else figures - round(share * figures),
                "status": (checked or {}).get("status", "?").lower() if checked else "?",
                "problems": (checked or {}).get("problems", []),
            })
        out.append({"path": c, "name": c.name, "rows": rows, "notes": notes,
                    "pending": pending(c, manifests),
                    "findings": (report or {}).get("collections", {}).get(c.name, [])})
    return out


def compare_index(root: Path, info: dict, db: Path, collections: list[dict]) -> list[str]:
    """Why the index is stale, as lines; empty when it is not."""
    why = []
    newer = sorted(f"{c['name']}/{r['slug']}" for c in collections for r in c["rows"]
                   if (c["path"] / "docs" / r["slug"] / "manifest.json").stat().st_mtime_ns > db.stat().st_mtime_ns)
    if newer:
        why.append("a manifest is newer than the index: " + listed(newer))
    on_disk = {(index_collection_name(root, c["path"]), r["slug"]): f"{c['name']}/{r['slug']}"
               for c in collections for r in c["rows"]}
    held = info["documents"]
    missing = sorted(label for key, label in on_disk.items() if key not in held)
    if missing:
        why.append("on disk, not in the index: " + listed(missing))
    gone = sorted(f"{root.name if coll == '.' else coll}/{slug}" for coll, slug in held if (coll, slug) not in on_disk)
    if gone:
        why.append("in the index, no longer on disk: " + listed(gone))
    return why


def listed(items: list[str]) -> str:
    more = f", and {len(items) - MAX_LISTED} more" if len(items) > MAX_LISTED else ""
    return ", ".join(items[:MAX_LISTED]) + more


# -------------------------------------------------------------------- eval

def read_eval(path: Path) -> dict:
    """The summary of an eval_search.py --json file, or SystemExit saying why
    the file is not one."""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        total = data["summary"]["all"]
        for key in ("n", "mrr", "hit@1", "hit@3", "hit@5"):
            if not isinstance(total[key], (int, float)):
                raise TypeError(key)
    except OSError as exc:
        sys.exit(f"{path.name}: cannot be read ({exc.__class__.__name__})")
    except (ValueError, KeyError, TypeError, AttributeError):
        sys.exit(f"{path.name} is not the output of eval_search.py --json (no numeric summary.all with "
                 "n, hit@1, hit@3, hit@5 and mrr)")
    stamp = datetime.datetime.fromtimestamp(path.stat().st_mtime, datetime.timezone.utc)
    return {"name": path.name, "date": stamp.strftime("%Y-%m-%d"), "total": total,
            "commit": data.get("git_commit") if isinstance(data.get("git_commit"), str) else None}


# -------------------------------------------------------------------- render

def render(root: Path, collections: list[dict], report: dict | None, why_no_report: str,
           index: dict | None, stale: list[str], evaluation: dict | None, pdf: bool,
           when: str, commit: str) -> str:
    docs = [r for c in collections for r in c["rows"]]
    chunks = sum(r["chunks"] or 0 for r in docs)
    L = [f"# Corpus status: {root.name}", "",
         f"Generated by scripts/corpus_status.py at {when}. Do not edit; it is rewritten.", "",
         f"Scripts commit: {commit}.", "",
         "## Summary", ""]
    L.append(f"- {len(collections)} collection(s), {len(docs)} document(s), {chunks:,} chunks")
    if index is None:
        L.append("- Index: none built yet")
    elif "error" in index:
        L.append(f"- Index: unreadable, {index['error']}")
    else:
        L.append("- Index: " + ("**STALE**, rebuild it" if stale else "up to date with the documents on disk"))
    if report:
        L.append(f"- Checks: {report.get('failing_checks', 0)} failing, {report.get('warnings', 0)} warning(s)")
    else:
        L.append(f"- Checks: not run ({why_no_report})")
    waiting = sum(len(c["pending"]["inbox"]) for c in collections)
    L.append(f"- Waiting in new_docs/: {waiting} PDF(s)" if waiting else "- Nothing waiting in new_docs/")
    L.append("")

    for c in collections:
        L += [f"## Collection: {c['name']}", ""]
        if c["rows"]:
            L += ["| slug | title | version | edition | converter | chunks | with pages | figures | unattached | check |",
                  "|---|---|---|---|---|---:|---:|---:|---:|---|"]
            for r in c["rows"]:
                L.append("| " + " | ".join(cell(x) for x in (
                    r["slug"], r["title"], r["version"], "current" if r["current"] else "superseded",
                    r["converter"], "-" if r["chunks"] is None else r["chunks"], pct(r["pages"]),
                    "-" if r["figures"] is None else r["figures"],
                    "-" if r["unattached"] is None else r["unattached"], r["status"])) + " |")
        else:
            L.append("No document converted yet.")
        L.append("")
        for note in c["notes"]:
            L.append(f"- Editions: {note}")
        p = c["pending"]
        if p["inbox"]:
            L.append("- Waiting in new_docs/: " + ", ".join(p["inbox"]))
        if p["set_aside"]:
            L.append("- Set aside in superseded.json, not converted: "
                     + ", ".join(f"{f} (superseded by {by})" for f, by in p["set_aside"]))
        if p["superseded_unreadable"]:
            L.append("- superseded.json is unreadable")
        if p["unaccounted"]:
            L.append("- PDFs no document accounts for: " + ", ".join(p["unaccounted"]))
        if not (c["notes"] or p["inbox"] or p["set_aside"] or p["superseded_unreadable"] or p["unaccounted"]):
            L.append("Nothing pending.")
        L.append("")

    L += ["## Search index", ""]
    if index is None:
        L.append(f"No index: {INDEX_NAME} is not at the corpus root. Build one with "
                 "`python scripts/build_search_db.py <corpus>`.")
    elif "error" in index:
        L.append(f"{INDEX_NAME}: {index['error']}.")
    else:
        meta = index["meta"]
        L += [f"- File: {INDEX_NAME}",
              f"- Built at: {meta.get('built_at') or 'not recorded'}",
              f"- Built by scripts commit: {meta.get('code_commit') or 'not recorded'}",
              f"- Holds: {len(index['documents'])} document(s), {meta.get('chunks', '?')} chunks, "
              f"{meta.get('figures', '?')} figures",
              "- Search flags: " + ", ".join(f"{label} {'on' if meta.get(key) == '1' else 'off'}"
                                            for key, label in FLAGS)]
        L.append("- State: " + ("**STALE**" if stale else "up to date"))
        for line in stale:
            L.append(f"  - {line}")
    L.append("")

    L += ["## Health", ""]
    if not report:
        L += [f"check_corpus.py's findings are not available: {why_no_report}.", ""]
    else:
        L.append("check_corpus.py " + ("with a content sample" if pdf else "without the content check (--no-pdf)")
                 + f": {report.get('failing_checks', 0)} failing check(s), {report.get('warnings', 0)} warning(s).")
        L.append("")
        findings = [(f"{d['collection']}/{d['folder']}", p) for d in sorted(
            report.get("documents", []), key=lambda d: (d["collection"], d["folder"])) for p in d.get("problems", [])]
        findings += [(f"{coll} (collection)", p) for coll, ps in sorted(report.get("collections", {}).items())
                     for p in ps]
        if not findings:
            L += ["No problems found.", ""]
        else:
            counts: dict[tuple[str, str], int] = {}
            for _where, p in findings:
                key = (p["severity"], p["check"])
                counts[key] = counts.get(key, 0) + p["count"]
            L += ["| severity | check | count |", "|---|---|---:|"]
            L += [f"| {sev} | {check} | {n} |" for (sev, check), n in sorted(counts.items(), key=lambda kv: (kv[0][0] != "FAIL", kv[0][1]))]
            L.append("")
            for where, p in findings:
                eg = "; e.g. " + "; ".join(cell(x)[:160] for x in p["examples"][:EXAMPLES]) if p.get("examples") else ""
                L.append(f"- {where}: {p['severity']} {p['check']} x{p['count']}{eg}")
            L.append("")

    if evaluation:
        t = evaluation["total"]
        L += ["## Search scores", "",
              f"From {evaluation['name']}, dated {evaluation['date']}"
              + (f", run on scripts commit {evaluation['commit']}" if evaluation["commit"] else "")
              + ". Scores go stale as the corpus changes and depend on the question set.", "",
              f"- Questions: {int(t['n'])}",
              f"- hit@1 {t['hit@1']:.0%}, hit@3 {t['hit@3']:.0%}, hit@5 {t['hit@5']:.0%}",
              f"- MRR {t['mrr']:.3f}", ""]
    return "\n".join(L).rstrip("\n") + "\n"


def scrub(text: str, root: Path) -> str:
    """No absolute path of this machine in the page, whatever a message quoted."""
    for form in {str(root), str(root.resolve()), root.as_posix(), root.resolve().as_posix()}:
        text = text.replace(form, ".")
    return text


def write_atomic(target: Path, text: str) -> None:
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=".STATUS.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.replace(tmp, target)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def main() -> int:
    utf8_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("corpus", type=Path, help="the corpus root (the folder the search index is built from)")
    ap.add_argument("--pdf", action="store_true", help="sample PDF content in the checks (slower)")
    ap.add_argument("--eval-result", type=Path, metavar="FILE",
                    help="add search scores from this eval_search.py --json file")
    args = ap.parse_args()

    root = args.corpus.resolve()
    if not root.is_dir():
        print(f"{root} is not a folder", file=sys.stderr)
        return 1
    known = editions.collections_under(root)
    waiting = editions.waiting_collections(root)
    problem = editions.layout_problem(root, known, waiting, INDEX_NAME, index_here=(root / INDEX_NAME).is_file())
    if problem:
        print(problem, file=sys.stderr)
        return 1
    if not known and not waiting:
        print(f"No collection under {root}: expected <collection>/docs/ or <collection>/{editions.INBOX_DIR}/*.pdf",
              file=sys.stderr)
        return 1
    evaluation = read_eval(args.eval_result.resolve()) if args.eval_result else None

    report, why = run_checker(root, args.pdf) if known else (None, "no document has been converted yet")
    collections = gather(root, report)
    db = root / INDEX_NAME
    index = read_index(db) if db.is_file() else None
    stale = compare_index(root, index, db, collections) if index and "error" not in index else []
    when = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    text = scrub(render(root, collections, report, why, index, stale, evaluation, args.pdf, when, scripts_commit() or "unknown"), root)
    target = root / STATUS_NAME
    try:
        write_atomic(target, text)
    except OSError as exc:
        print(f"{STATUS_NAME} was not written: {exc.__class__.__name__}", file=sys.stderr)
        return 1
    print(f"{STATUS_NAME} -> {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
