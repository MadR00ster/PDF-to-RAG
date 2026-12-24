"""
Provenance: which release of these scripts built what, what a corpus says
about itself, and which corpora this machine knows. Standard library only.

Three records, each kept where it cannot drift from what it describes:

  the stamp       {"code_version", "code_commit", "code_dirty"}: the release in
                  the VERSION file at the top of this repo, the checkout's short
                  git commit, and whether the scripts had uncommitted changes.
                  Every converter puts it in the manifest's `converter`, and
                  build_search_db.py in the index's meta table. Unknown parts
                  are "" (or null for code_dirty), never guessed.

  corpus.json     at a corpus root: an id that stays with the corpus when it is
                  moved or copied, its name, what created it, and a history of
                  the conversions and index builds made in it. It holds no path
                  of this machine: a corpus is synced and handed on.

  the registry    ~/.pdf-to-rag/corpora.json: where the corpora on this machine
                  are. Pointers only, so it can be thrown away and found again
                  with `corpus.py scan`. $PDF_TO_RAG_REGISTRY names another
                  file, or `off` to keep none.

Bump VERSION when a change alters what a conversion or an index holds, so
that `corpus.py outdated` can tell which documents predate it.

Nothing here may stop a conversion or a build: the document or the index is
already written when a record is made, and a record that cannot be written is
one line on stderr.
"""
from __future__ import annotations

import contextlib
import datetime
import functools
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _common import scripts_commit  # noqa: E402

VERSION_FILE = HERE.parent / "VERSION"
RECORD_NAME = "corpus.json"
RECORD_SCHEMA_VERSION = 1
REGISTRY_SCHEMA_VERSION = 1
REGISTRY_ENV = "PDF_TO_RAG_REGISTRY"
CORPORA_ENV = "PDF_TO_RAG_CORPORA"
# The oldest entries go first once a history is this long: the file is read
# and rewritten whole on every conversion.
HISTORY_MAX = 200
TOOL_NAME = "PDF-to-RAG"


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------ the stamp

@functools.lru_cache(maxsize=None)
def code_version() -> str:
    """The release in the VERSION file, or "" where a copy of the scripts was
    made without it."""
    try:
        text = VERSION_FILE.read_text(encoding="utf-8-sig").strip()
    except (OSError, ValueError):
        return ""
    return text if re.fullmatch(r"\d+(\.\d+)*[0-9A-Za-z.+-]*", text) else ""


@functools.lru_cache(maxsize=None)
def code_dirty() -> bool | None:
    """Whether the scripts or VERSION differ from the commit scripts_commit()
    names, untracked files included. None where that cannot be told."""
    try:
        r = subprocess.run(["git", "-C", str(HERE.parent), "status", "--porcelain", "--", "scripts", "VERSION"],
                           capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    return bool(r.stdout.strip()) if r.returncode == 0 else None


@functools.lru_cache(maxsize=None)
def _commit() -> str:
    return scripts_commit()


def stamp() -> dict:
    return {"code_version": code_version(), "code_commit": _commit(), "code_dirty": code_dirty()}


def describe(code: dict | None) -> str:
    """A stamp as people read it: "0.1.0 (abc1234, modified)", or "unknown"."""
    code = code if isinstance(code, dict) else {}
    version, commit = code.get("code_version") or "", code.get("code_commit") or ""
    dirty = code.get("code_dirty") in (True, "1")
    inside = ", ".join(x for x in (commit, "modified" if dirty else "") if x)
    if version:
        return f"{version} ({inside})" if inside else version
    return f"commit {inside}" if commit else "unknown"


def version_key(version: str | None) -> tuple[int, ...] | None:
    """A release as numbers that order: "0.10.1" after "0.9". None for none."""
    numbers = re.findall(r"\d+", (version or "").split("+")[0].split("-")[0])
    return tuple(int(n) for n in numbers) if numbers else None


def older_than(version: str | None, than: str | None) -> bool | None:
    """Whether `version` is an earlier release than `than`; None if either is
    unknown."""
    a, b = version_key(version), version_key(than)
    if a is None or b is None:
        return None
    width = max(len(a), len(b))
    return a + (0,) * (width - len(a)) < b + (0,) * (width - len(b))


@functools.lru_cache(maxsize=None)
def repository_url() -> str:
    """Where this checkout was cloned from, without any credentials its URL
    carried, or ""."""
    try:
        r = subprocess.run(["git", "-C", str(HERE.parent), "remote", "get-url", "origin"],
                           capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return ""
    url = r.stdout.strip() if r.returncode == 0 else ""
    if "://" not in url:
        return url.split("@", 1)[-1] if re.match(r"^[\w.-]+@[\w.-]+:", url) else ""
    parts = urlsplit(url)
    host = parts.hostname or ""
    # A checkout made through a local proxy names the proxy, which tells
    # nobody where the scripts came from.
    if host in ("localhost", "127.0.0.1", "::1") or not host:
        return ""
    return urlunsplit((parts.scheme, host + (f":{parts.port}" if parts.port else ""), parts.path, "", ""))


def relation(code: dict | None) -> str:
    """How a stamp stands to this checkout: "current", "behind" (an earlier
    release, or a commit this checkout descends from), "ahead", "differs" (a
    commit on another line of history) or "unknown"."""
    code = code if isinstance(code, dict) else {}
    version, commit = code.get("code_version") or "", code.get("code_commit") or ""
    mine_version, mine_commit = code_version(), _commit()
    if not version and not commit:
        return "unknown"
    if commit and mine_commit and commit == mine_commit:
        return "current"
    older = older_than(version, mine_version)
    if older:
        return "behind"
    if older is False and older_than(mine_version, version):
        return "ahead"
    if commit and mine_commit:
        for a, b, verdict in ((commit, mine_commit, "behind"), (mine_commit, commit, "ahead")):
            try:
                r = subprocess.run(["git", "-C", str(HERE.parent), "merge-base", "--is-ancestor", a, b],
                                   capture_output=True, timeout=20)
            except (OSError, subprocess.SubprocessError):
                return "differs"
            if r.returncode == 0:
                return verdict
        return "differs"
    if version and mine_version and version == mine_version:
        return "current"
    return "unknown"


# -------------------------------------------------------------- corpus.json

def write_json(target: Path, data) -> None:
    """Replace the file whole: no reader, sync client or crash meets half of it."""
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        os.replace(tmp, target)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def read_record(root: Path) -> dict | None:
    """The corpus's record, or None where there is none. ValueError for a file
    that is there and is not one: it is never replaced with a new record."""
    path = Path(root) / RECORD_NAME
    if not path.is_file():
        return None
    try:
        record = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"{path} cannot be read as JSON ({exc.__class__.__name__})")
    if not isinstance(record, dict) or not isinstance(record.get("id"), str) or not record["id"]:
        raise ValueError(f"{path} is not a corpus record: it has no id")
    if not isinstance(record.get("history"), list):
        record["history"] = []
    return record


def new_record(root: Path, name: str | None = None) -> dict:
    return {"schema_version": RECORD_SCHEMA_VERSION, "id": uuid.uuid4().hex,
            "name": name or Path(root).name, "created_at": now(),
            "created_by": {"tool": TOOL_NAME, "repository": repository_url(), **stamp()},
            "history": []}


def event(action: str, script: str, detail: str = "") -> dict:
    return {"at": now(), "action": action, "script": script, **stamp(), **({"detail": detail} if detail else {})}


def record_event(root: Path, action: str, script: str, detail: str = "", create: bool = True,
                 name: str | None = None) -> dict | None:
    """Append one line to the corpus's history, and keep the registry pointing
    at it. With `create`, a corpus that has no record gets one first, its
    history starting here. Returns the record, or None where none was written;
    never raises."""
    root = Path(root).resolve()
    try:
        record = read_record(root)
        if record is None:
            if not create:
                return None
            record = new_record(root, name)
        record["history"] = (record["history"] + [event(action, script, detail)])[-HISTORY_MAX:]
        write_json(root / RECORD_NAME, record)
    except (OSError, ValueError) as exc:
        print(f"note: {RECORD_NAME} was not updated ({exc})", file=sys.stderr)
        return None
    register(root, record, quiet=True)
    return record


def corpus_root_of(collection: Path) -> Path | None:
    """The corpus a collection is in, where that is recorded: the collection
    itself when it is a corpus of one, else the folder above it. None where
    neither has a record: a first conversion cannot tell which of the two the
    corpus root will be, and the index build, which is given the root, can."""
    for folder in (collection, collection.parent):
        if (folder / RECORD_NAME).is_file():
            return folder
    return None


def record_conversion(out_root: Path, slug: str, script: str) -> None:
    """A converter's line in the history of the corpus it wrote into, if that
    corpus has a record."""
    out_root = Path(out_root).resolve()
    if out_root.name != "docs":
        return
    collection = out_root.parent
    root = corpus_root_of(collection)
    if root is not None:
        record_event(root, "convert", script, slug if root == collection else f"{collection.name}/{slug}",
                     create=False)


def index_summary(db: Path) -> str:
    """"12 documents, 3456 chunks" for an index, or "" if it cannot be read."""
    try:
        with contextlib.closing(sqlite3.connect(f"{Path(db).resolve().as_uri()}?mode=ro", uri=True)) as con:
            documents = con.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            chunks = dict(con.execute("SELECT key, value FROM meta")).get("chunks", "?")
    except sqlite3.Error:
        return ""
    return f"{documents} document(s), {chunks} chunks"


# -------------------------------------------------------------- the registry

def config_dir() -> Path:
    return Path.home() / ".pdf-to-rag"


def registry_path() -> Path | None:
    """The registry file, or None when $PDF_TO_RAG_REGISTRY says `off`."""
    named = os.environ.get(REGISTRY_ENV, "").strip()
    if named.lower() in ("off", "none", "0"):
        return None
    return Path(named).expanduser().resolve() if named else config_dir() / "corpora.json"


def corpora_home() -> Path:
    """Where `corpus.py new` makes a corpus unless told otherwise."""
    named = os.environ.get(CORPORA_ENV, "").strip()
    return Path(named).expanduser().resolve() if named else Path.home() / "pdf-to-rag" / "corpora"


def same_path(a, b) -> bool:
    return os.path.normcase(os.path.realpath(str(a))) == os.path.normcase(os.path.realpath(str(b)))


def load_registry() -> dict:
    """{"schema_version", "corpora": [{"id", "name", "path", "registered_at"}]}.
    ValueError for a file that is there and is not one."""
    path = registry_path()
    empty = {"schema_version": REGISTRY_SCHEMA_VERSION, "corpora": []}
    if path is None or not path.is_file():
        return empty
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"{path} cannot be read as JSON ({exc.__class__.__name__}). Mend or delete it; "
                         "`corpus.py scan <folder>` finds the corpora again.")
    if not isinstance(data, dict) or not isinstance(data.get("corpora"), list):
        raise ValueError(f"{path} is not a registry of corpora. Mend or delete it; "
                         "`corpus.py scan <folder>` finds the corpora again.")
    data["corpora"] = [e for e in data["corpora"] if isinstance(e, dict) and isinstance(e.get("path"), str)]
    return data


def save_registry(data: dict) -> None:
    path = registry_path()
    if path is not None:
        data["corpora"].sort(key=lambda e: (str(e.get("name", "")).lower(), e["path"]))
        write_json(path, data)


def holds(path: str, corpus_id: str) -> bool:
    """Whether the corpus with this id is (still) at `path`."""
    try:
        record = read_record(Path(path))
    except ValueError:
        return False
    return bool(record) and record["id"] == corpus_id


def register(root: Path, record: dict | None = None, quiet: bool = False) -> str:
    """Point the registry at the corpus at `root`. Returns what it did:
    "added", "moved" (the entry for this corpus named a folder it has left),
    "kept", or "" when nothing could be done. A copy of a corpus, the original
    still in place, is a second entry: two folders, both real.

    With `quiet`, a registry that cannot be read or written is one line on
    stderr; otherwise the error is the caller's."""
    try:
        if registry_path() is None:
            return ""
        root = Path(root).resolve()
        record = record or read_record(root)
        if record is None:
            return ""
        data = load_registry()
        entries = data["corpora"]
        done = ""
        for e in entries:
            if same_path(e["path"], root):
                done = "kept"
                if (e.get("id"), e.get("name")) != (record["id"], record.get("name")):
                    e.update(id=record["id"], name=record.get("name") or root.name)
                    save_registry(data)
                return done
        for e in entries:
            if e.get("id") == record["id"] and not holds(e["path"], record["id"]):
                e.update(path=str(root), name=record.get("name") or root.name)
                done = "moved"
                break
        else:
            entries.append({"id": record["id"], "name": record.get("name") or root.name, "path": str(root),
                            "registered_at": now()})
            done = "added"
        save_registry(data)
        return done
    except (OSError, ValueError) as exc:
        if not quiet:
            raise
        print(f"note: the registry of corpora was not updated ({exc})", file=sys.stderr)
        return ""
