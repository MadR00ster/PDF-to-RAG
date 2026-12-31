"""provenance.py and corpus.py: which release built what, what a corpus says
about itself, and the registry of corpora on one machine."""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _support import PY, ROOT, SCRIPTS, WS, gadget_fixture, load_script, schema_errors  # noqa: E402

VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def meta(db: Path) -> dict[str, str]:
    con = sqlite3.connect(db)
    try:
        return dict(con.execute("SELECT key, value FROM meta"))
    finally:
        con.close()


def record(root: Path) -> dict:
    return json.loads((root / "corpus.json").read_text(encoding="utf-8"))


class Machine:
    """One machine's state, in a folder: its registry, where `new` makes
    corpora, and the editor config the served column reads."""

    def __init__(self, home: Path):
        self.home = home
        self.registry = home / "state" / "corpora.json"
        self.corpora = home / "corpora"
        self.copilot = home / "copilot"

    def env(self, **more: str) -> dict:
        return {**os.environ, "PDF_TO_RAG_REGISTRY": str(self.registry), "PDF_TO_RAG_CORPORA": str(self.corpora),
                "COPILOT_HOME": str(self.copilot), **more}

    def run(self, script: str, *args: str, **more: str) -> subprocess.CompletedProcess:
        return subprocess.run([PY, str(SCRIPTS / script), *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=self.env(**more), stdin=subprocess.DEVNULL)

    def ok(self, script: str, *args: str, **more: str) -> str:
        r = self.run(script, *args, **more)
        assert r.returncode == 0, f"{script} {' '.join(args)}\n{r.stdout}{r.stderr}"
        return r.stdout

    def registered(self) -> list[dict]:
        return json.loads(self.registry.read_text(encoding="utf-8"))["corpora"] if self.registry.is_file() else []

    def rows(self) -> dict[str, dict]:
        return {r["name"]: r for r in json.loads(self.ok("corpus.py", "list", "--json"))["corpora"]}


class CorpusTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.tmp = Path(cls._tmp.name).resolve()
        # One corpus made the way a person makes one: new, a PDF dropped in, update.
        cls.first = Machine(cls.tmp / "first")
        cls.new_output = cls.first.ok("corpus.py", "new", "demo", "--collection", "Gadgets")
        cls.demo = cls.first.corpora / "demo"
        cls.after_new = record(cls.demo)
        gadget_fixture(cls.demo / "Gadgets" / "new_docs" / "gadget.pdf", "2026.1", ["Unpacking", "Mounting", "Cloud Sync"])
        titles = cls.tmp / "titles.json"
        titles.write_text(json.dumps({"gadget.pdf": "Gadget Guide"}), encoding="utf-8")
        cls.update_output = cls.first.ok("corpus.py", "update", "demo", "--", "--titles", str(titles))

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def machine(self, name: str) -> Machine:
        return Machine(self.tmp / name)

    def copy_of_demo(self, name: str) -> Path:
        dest = self.tmp / name
        shutil.copytree(self.demo, dest)
        return dest

    # ------------------------------------------------------------- new

    def test_63_new_makes_a_corpus_outside_the_checkout_and_registers_it(self):
        self.assertIn(str(self.demo / "Gadgets" / "new_docs"), self.new_output)
        self.assertTrue((self.demo / "Gadgets" / "new_docs").is_dir())
        self.assertNotIn(ROOT, self.demo.parents, "a corpus is not made inside the checkout")
        made = self.after_new
        self.assertEqual((made["name"], made["schema_version"]), ("demo", 1))
        self.assertRegex(made["id"], r"^[0-9a-f]{32}$")
        self.assertEqual(made["created_by"]["code_version"], VERSION)
        self.assertEqual([e["action"] for e in made["history"]], ["create"])
        entry, = self.first.registered()
        self.assertEqual((entry["id"], entry["name"], Path(entry["path"])), (made["id"], "demo", self.demo))

    def test_63a_new_refuses_a_name_taken_and_a_folder_in_use(self):
        m = self.machine("t63a")
        m.ok("corpus.py", "new", "one")
        r = m.run("corpus.py", "new", "ONE")
        self.assertEqual(r.returncode, 1)
        self.assertIn("already registered", r.stderr)
        busy = self.tmp / "t63a-busy"
        busy.mkdir()
        (busy / "notes.txt").write_text("mine", encoding="utf-8")
        r = m.run("corpus.py", "new", "two", "--path", str(busy))
        self.assertEqual(r.returncode, 1)
        self.assertIn("not empty", r.stderr)
        self.assertEqual(sorted(p.name for p in busy.iterdir()), ["notes.txt"])
        for bad in ("../up", ".hidden", "docs/x"):
            self.assertEqual(m.run("corpus.py", "new", bad).returncode, 1, bad)
        self.assertEqual(m.run("corpus.py", "new", "three", "--collection", "docs").returncode, 1)
        self.assertEqual([e["name"] for e in m.registered()], ["one"])

    # ---------------------------------------------------- the stamp, the history

    def test_63b_a_document_and_an_index_say_which_release_built_them(self):
        manifest = json.loads((self.demo / "Gadgets" / "docs" / "gadget-2026-1" / "manifest.json").read_text(encoding="utf-8"))
        conv = manifest["converter"]
        self.assertEqual(conv["code_version"], VERSION)
        git = subprocess.run(["git", "-C", str(SCRIPTS), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
        self.assertEqual(conv["code_commit"], git.stdout.strip() if git.returncode == 0 else "")
        self.assertIn(conv["code_dirty"], (True, False, None))
        schema = json.loads((SCRIPTS / "manifest.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema_errors(manifest, schema), [])
        self.assertEqual(set(schema["properties"]["converter"]["properties"]) - set(conv), set(),
                         "the schema names a converter field the converters do not write")

        m = meta(self.demo / "mcp-index.sqlite3")
        self.assertEqual((m["code_version"], m["code_commit"]), (VERSION, conv["code_commit"]))
        self.assertIn(m["code_dirty"], ("1", "0", ""))
        page = (self.demo / "STATUS.md").read_text(encoding="utf-8")
        self.assertIn(f"Scripts version: {VERSION}.", page)
        self.assertIn(f"- Built by scripts version: {VERSION}", page)

    def test_63c_the_history_holds_each_conversion_and_the_index_that_was_swapped_in(self):
        made = record(self.demo)
        self.assertEqual(made["id"], self.after_new["id"])
        self.assertEqual([(e["action"], e["script"], e.get("detail")) for e in made["history"]],
                         [("create", "corpus.py", "Gadgets"),
                          ("convert", "convert_manual.py", "Gadgets/gadget-2026-1"),
                          ("index", "update_corpus.py", "1 document(s), 4 chunks")])
        for e in made["history"]:
            self.assertEqual(e["code_version"], VERSION)
        # A corpus is synced and handed on: its record names no folder of this machine.
        self.assertNotIn(str(self.tmp), (self.demo / "corpus.json").read_text(encoding="utf-8"))
        self.assertNotIn(self.tmp.as_posix(), (self.demo / "corpus.json").read_text(encoding="utf-8"))

    def test_63d_a_run_that_changes_nothing_leaves_the_record_as_it_is(self):
        root = self.copy_of_demo("t63d")
        m = self.machine("t63d-machine")
        before = (root / "corpus.json").read_bytes()
        m.ok("update_corpus.py", str(root))
        m.ok("update_corpus.py", str(root), "--dry-run")
        m.ok("corpus_status.py", str(root))
        self.assertEqual((root / "corpus.json").read_bytes(), before)

    def test_63e_a_corpus_made_by_hand_gets_its_record_from_the_build_of_its_index(self):
        root = WS.fresh(WS.corpus(), "t63e")
        m = self.machine("t63e-machine")
        self.assertFalse((WS.corpus() / "corpus.json").exists(), "a converter alone starts no record")
        # A scratch build serves nobody: no record, no line in the registry.
        m.ok("build_search_db.py", str(root), "--out", str(self.tmp / "t63e-scratch.sqlite3"))
        self.assertFalse((root / "corpus.json").exists())
        self.assertEqual(m.registered(), [])

        m.ok("build_search_db.py", str(root), "--no-status")
        made = record(root)
        self.assertEqual([(e["action"], e["script"]) for e in made["history"]], [("index", "build_search_db.py")])
        self.assertEqual(made["name"], root.name)
        entry, = m.registered()
        # Resolved: the registry holds the folder's real path, and WS names its
        # workspace as the temp folder is given, a short name on Windows.
        self.assertEqual((entry["id"], Path(entry["path"])), (made["id"], root.resolve()))

        # The next build adds a line to the same record; the registry keeps one entry.
        m.ok("build_search_db.py", str(root), "--no-status")
        again = record(root)
        self.assertEqual((again["id"], again["created_at"]), (made["id"], made["created_at"]))
        self.assertEqual(len(again["history"]), 2)
        self.assertEqual(len(m.registered()), 1)

    def test_63f_a_record_or_registry_that_cannot_be_used_never_fails_a_build(self):
        root = WS.fresh(WS.corpus(), "t63f")
        m = self.machine("t63f-machine")
        (root / "corpus.json").write_text("{ not json", encoding="utf-8")
        m.registry.parent.mkdir(parents=True)
        m.registry.write_text("[1, 2", encoding="utf-8")
        r = m.run("build_search_db.py", str(root), "--no-status")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("corpus.json was not updated", r.stderr)
        self.assertEqual((root / "corpus.json").read_text(encoding="utf-8"), "{ not json", "it was not replaced")

        (root / "corpus.json").unlink()
        r = m.run("build_search_db.py", str(root), "--no-status")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("registry of corpora was not updated", r.stderr)
        self.assertEqual(m.registry.read_text(encoding="utf-8"), "[1, 2", "it was not replaced")
        self.assertTrue((root / "corpus.json").is_file())
        r = m.run("corpus.py", "list")
        self.assertEqual(r.returncode, 1)
        self.assertIn("scan", r.stderr)

        # `off` keeps no registry, and the corpus still records itself.
        other = WS.fresh(WS.corpus(), "t63f-off")
        r = m.run("build_search_db.py", str(other), "--no-status", PDF_TO_RAG_REGISTRY="off")
        self.assertEqual((r.returncode, r.stderr.count("registry")), (0, 0), r.stderr)
        self.assertTrue((other / "corpus.json").is_file())

    # ------------------------------------------------------------- list

    def test_63g_list_shows_each_corpus_as_it_stands(self):
        row = self.first.rows()["demo"]
        self.assertEqual((row["state"], row["documents"], row["collections"], row["waiting"]), ("ok", 1, 1, 0))
        self.assertEqual((row["index"], row["stale"]), ("up to date", []))
        self.assertEqual(row["built_with"]["code_version"], VERSION)
        self.assertEqual(row["built_with_relation"], "current")
        self.assertEqual(row["checks"], {"failing": 0, "warnings": 0})
        self.assertEqual(row["served"], [])
        text = self.first.ok("corpus.py", "list")
        self.assertIn("up to date, built ", text)
        self.assertIn(f"{VERSION} (", text)

        # On a copy: a PDF dropped in waits, and a document the index lacks makes it stale.
        root = self.copy_of_demo("t63g")
        m = self.machine("t63g-machine")
        m.ok("corpus.py", "add", str(root))
        gadget_fixture(root / "Gadgets" / "new_docs" / "gadget.pdf", "2027.1", ["Unpacking", "Mounting", "Offline Mode"])
        self.assertEqual((m.rows()["demo"]["waiting"], m.rows()["demo"]["index"]), (1, "up to date"))
        m.ok("convert_manual.py", str(root / "Gadgets" / "new_docs" / "gadget.pdf"), "--title", "Gadget Guide")
        row = m.rows()["demo"]
        self.assertEqual((row["documents"], row["waiting"], row["index"]), (2, 0, "stale"))
        self.assertIn("gadget-2027-1", " ".join(row["stale"]))
        self.assertEqual(row["last_event"]["action"], "convert")
        self.assertIn("STALE", m.ok("corpus.py", "list"))

    def test_63h_an_index_from_an_earlier_release_is_behind(self):
        root = self.copy_of_demo("t63h")
        m = self.machine("t63h-machine")
        m.ok("corpus.py", "add", str(root))
        con = sqlite3.connect(root / "mcp-index.sqlite3")
        con.execute("UPDATE meta SET value = '0.0.1' WHERE key = 'code_version'")
        con.execute("UPDATE meta SET value = '0000000' WHERE key = 'code_commit'")
        con.commit()
        con.close()
        row = m.rows()["demo"]
        self.assertEqual((row["built_with"]["code_version"], row["built_with_relation"]), ("0.0.1", "behind"))
        # An index from before releases were recorded is unknown, not guessed at.
        con = sqlite3.connect(root / "mcp-index.sqlite3")
        con.execute("DELETE FROM meta WHERE key IN ('code_version', 'code_commit', 'code_dirty')")
        con.commit()
        con.close()
        self.assertEqual(m.rows()["demo"]["built_with_relation"], "unknown")

    def test_63i_served_is_read_from_the_editor_config(self):
        root = self.copy_of_demo("t63i")
        m = self.machine("t63i-machine")
        m.ok("corpus.py", "add", str(root))
        log = self.tmp / "t63i-calls.jsonl"
        log.write_text("{}\n", encoding="utf-8")
        m.copilot.mkdir(parents=True)
        (m.copilot / "mcp-config.json").write_text(json.dumps({"mcpServers": {
            "other": {"command": "python", "args": ["x.py", "--db", str(self.tmp / "elsewhere.sqlite3")]},
            "demo-docs": {"command": "python", "args": [str(root / "mcp_server.py"), "--db", str(root / "mcp-index.sqlite3")],
                          "env": {"PDF_TO_RAG_LOG": str(log)}}}}), encoding="utf-8")
        row = m.rows()["demo"]
        self.assertEqual(row["served"], ["copilot: demo-docs"])
        self.assertRegex(row["last_used"], r"^\d{4}-\d\d-\d\dT")

    def test_63j_the_page_is_written_when_asked_for_and_kept_fresh_after(self):
        m = self.machine("t63j")
        # `new` takes no such name; a record written elsewhere may hold anything.
        m.ok("corpus.py", "new", "plain")
        path = m.corpora / "plain" / "corpus.json"
        path.write_text(json.dumps({**record(m.corpora / "plain"), "name": "a <b> & c"}), encoding="utf-8")
        m.ok("corpus.py", "add", str(m.corpora / "plain"))
        page = m.corpora / "STATUS.html"
        self.assertFalse(page.exists(), "no page until one is asked for")
        out = m.ok("corpus.py", "list", "--html")
        self.assertIn(str(page), out)
        text = page.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("<!DOCTYPE html>"))
        self.assertIn("a &lt;b&gt; &amp; c", text)
        self.assertNotIn("<b>", text)
        self.assertNotIn("http", text.replace("file://", ""), "the page loads nothing from anywhere")
        # Once it is there, a command that changes the list rewrites it.
        m.ok("corpus.py", "new", "second")
        self.assertIn("second", page.read_text(encoding="utf-8"))
        m.ok("corpus.py", "forget", "second")
        self.assertNotIn(">second<", page.read_text(encoding="utf-8"))
        # A named file leaves the default one alone.
        elsewhere = self.tmp / "t63j-out" / "corpora.html"
        m.ok("corpus.py", "list", "--html", str(elsewhere))
        self.assertTrue(elsewhere.is_file())

    # --------------------------------------------------- add, scan, forget

    def test_63k_a_moved_corpus_is_found_again_and_a_copy_is_a_second_entry(self):
        m = self.machine("t63k")
        shelf = self.tmp / "t63k-shelf"
        root = shelf / "here" / "demo"
        shutil.copytree(self.demo, root)
        m.ok("corpus.py", "add", str(root))
        moved = shelf / "there" / "deeper" / "demo-moved"
        moved.parent.mkdir(parents=True)
        shutil.move(root, moved)
        row = m.rows()["demo"]
        self.assertEqual(row["state"], "missing")
        self.assertIn("MISSING", m.ok("corpus.py", "list"))
        self.assertEqual(m.run("corpus.py", "status", "demo").returncode, 1)

        out = m.ok("corpus.py", "scan", str(shelf))
        self.assertIn("1 moved", out)
        entry, = m.registered()
        self.assertEqual(Path(entry["path"]), moved)
        self.assertEqual(m.rows()["demo"]["state"], "ok")

        # A copy beside the original is a second corpus folder with the same id.
        shutil.copytree(moved, shelf / "copy")
        self.assertIn("1 added", m.ok("corpus.py", "scan", str(shelf)))
        self.assertEqual(sorted(Path(e["path"]).name for e in m.registered()), ["copy", "demo-moved"])
        r = m.run("corpus.py", "status", "demo")
        self.assertEqual(r.returncode, 1)
        self.assertIn("names 2 corpora", r.stderr)
        self.assertIn("History", m.ok("corpus.py", "status", str(shelf / "copy")))

    def test_63l_add_takes_in_an_older_corpus_and_refuses_what_is_not_one(self):
        m = self.machine("t63l")
        root = WS.fresh(WS.corpus(), "t63l")
        out = m.ok("corpus.py", "add", str(root), "--name", "widgets")
        self.assertIn("had no record", out)
        made = record(root)
        self.assertEqual((made["name"], made["history"][0]["action"]), ("widgets", "adopt"))
        self.assertIn("Already registered", m.ok("corpus.py", "add", str(root)))
        self.assertEqual(record(root), made)
        row = m.rows()["widgets"]
        self.assertEqual((row["documents"], row["index"], row["checks"]), (4, "none", None))

        empty = self.tmp / "t63l-empty"
        empty.mkdir()
        r = m.run("corpus.py", "add", str(empty))
        self.assertEqual(r.returncode, 1)
        self.assertIn("does not look like a corpus", r.stderr)
        self.assertEqual(list(empty.iterdir()), [])

    def test_63m_scan_names_an_indexed_folder_that_has_no_record(self):
        m = self.machine("t63m")
        shelf = self.tmp / "t63m-shelf"
        root = shelf / "old"
        shutil.copytree(self.demo, root)
        (root / "corpus.json").unlink()
        out = m.ok("corpus.py", "scan", str(shelf))
        self.assertIn("0 corpus(es)", out)
        self.assertIn(f'corpus.py add "{root}"', out)
        self.assertEqual(m.registered(), [])

    def test_63n_forget_deletes_nothing(self):
        m = self.machine("t63n")
        root = self.copy_of_demo("t63n-corpus")
        m.ok("corpus.py", "add", str(root))
        files = sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))
        out = m.ok("corpus.py", "forget", "demo")
        self.assertIn("Nothing was deleted", out)
        self.assertEqual(m.registered(), [])
        self.assertEqual(sorted(p.relative_to(root).as_posix() for p in root.rglob("*")), files)
        self.assertEqual(m.run("corpus.py", "forget", "demo").returncode, 1)

    # --------------------------------------------------- outdated, update, install

    def test_63o_outdated_names_documents_an_earlier_release_converted(self):
        m = self.machine("t63o")
        root = WS.fresh(WS.corpus(), "t63o")       # four documents, converted now
        m.ok("corpus.py", "add", str(root))
        self.assertIn(f"every document was converted by {VERSION} or later", m.ok("corpus.py", "outdated"))

        for slug, change in (("prose", lambda c: c.update(code_version="0.0.1")),
                             ("tiny", lambda c: [c.pop(k) for k in ("code_version", "code_commit", "code_dirty")])):
            path = root / "docs" / slug / "manifest.json"
            manifest = json.loads(path.read_text(encoding="utf-8"))
            change(manifest["converter"])
            path.write_text(json.dumps(manifest), encoding="utf-8")
        out = m.ok("corpus.py", "outdated", root.name)
        self.assertIn(f"2 document(s) converted before {VERSION}", out)
        self.assertRegex(out, r"(?m)^  prose\s+0\.0\.1 ")
        self.assertRegex(out, r"(?m)^  tiny\s+release not recorded")
        self.assertNotRegex(out, r"(?m)^  (ref|nested)\s")
        self.assertIn("4 document(s) converted before 99.0", m.ok("corpus.py", "outdated", "--since", "99.0"))
        self.assertIn("1 document(s) converted before 0.0.1", m.ok("corpus.py", "outdated", "--since", "0.0.1"))

    def test_63p_update_all_runs_each_corpus_and_reports_one_that_is_gone(self):
        m = self.machine("t63p")
        root = self.copy_of_demo("t63p-corpus")
        m.ok("corpus.py", "add", str(root))
        gone = self.copy_of_demo("t63p-gone")
        (gone / "corpus.json").write_text(json.dumps({**record(gone), "id": "f" * 32, "name": "gone"}), encoding="utf-8")
        m.ok("corpus.py", "add", str(gone))
        shutil.rmtree(gone)
        r = m.run("corpus.py", "update", "--all", "--", "--dry-run")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("===== demo:", r.stdout)
        self.assertIn("Dry run: nothing was changed.", r.stdout)
        self.assertIn("MISSING: the folder is gone; skipped.", r.stdout)
        self.assertEqual(m.run("corpus.py", "update").returncode, 1)

    def test_63q_install_goes_through_the_copy_of_the_server_beside_the_index(self):
        m = self.machine("t63q")
        root = self.copy_of_demo("t63q-corpus")
        m.ok("corpus.py", "add", str(root))
        self.assertFalse((root / "mcp_server.py").exists())
        # --uninstall touches no environment: nothing is registered, and it says so.
        out = m.ok("corpus.py", "install", "demo", "--uninstall")
        self.assertTrue((root / "mcp_server.py").is_file())
        self.assertIn("has no entry for", out)
        empty = self.machine("t63q-empty")
        empty.ok("corpus.py", "new", "blank")
        r = empty.run("corpus.py", "install", "blank")
        self.assertEqual(r.returncode, 1)
        self.assertIn("has no index yet", r.stderr)

    def test_63t_search_answers_in_the_terminal_from_the_index_the_server_reads(self):
        out = self.first.ok("corpus.py", "search", "demo", "cloud", "sync")
        self.assertIn('result(s) for "cloud sync"', out)
        self.assertIn("Cloud Sync", out)
        self.assertIn("No matches", self.first.ok("corpus.py", "search", "demo", "zzzunknownword"))
        empty = self.machine("t63t-empty")
        empty.ok("corpus.py", "new", "blank")
        r = empty.run("corpus.py", "search", "blank", "anything")
        self.assertEqual(r.returncode, 1)
        self.assertIn("has no index yet", r.stderr)

    # ------------------------------------------------------------- provenance

    def test_63r_releases_order_by_number_and_unknown_is_not_guessed(self):
        prov = load_script("provenance")
        self.assertEqual(prov.code_version(), VERSION)
        self.assertRegex(VERSION, r"^\d+\.\d+\.\d+$")
        self.assertTrue(prov.older_than("0.9", "0.10.1"))
        self.assertFalse(prov.older_than("1.0", "1.0.0"))
        self.assertFalse(prov.older_than("1.2.0", "1.1.9"))
        self.assertIsNone(prov.older_than("", "1.0"))
        self.assertIsNone(prov.older_than(None, "1.0"))
        self.assertEqual(prov.describe({"code_version": "1.2.0", "code_commit": "abc1234", "code_dirty": True}),
                         "1.2.0 (abc1234, modified)")
        self.assertEqual(prov.describe({"code_version": "1.2.0", "code_commit": "", "code_dirty": None}), "1.2.0")
        self.assertEqual(prov.describe({"code_commit": "abc1234"}), "commit abc1234")
        self.assertEqual(prov.describe({}), "unknown")
        self.assertEqual(prov.describe(None), "unknown")
        self.assertEqual(prov.relation({}), "unknown")
        self.assertEqual(prov.relation({"code_version": "0.0.1", "code_commit": "0000000"}), "behind")
        self.assertEqual(prov.relation({"code_version": "999.0", "code_commit": "0000000"}), "ahead")

    def test_63s_a_history_keeps_its_newest_lines(self):
        prov = load_script("provenance")
        root = self.tmp / "t63s"
        root.mkdir()
        old = os.environ["PDF_TO_RAG_REGISTRY"]
        os.environ["PDF_TO_RAG_REGISTRY"] = "off"
        try:
            self.assertIsNone(prov.record_event(root, "convert", "x.py", "nothing here", create=False))
            self.assertFalse((root / "corpus.json").exists())
            for n in range(prov.HISTORY_MAX + 5):
                prov.record_event(root, "index", "x.py", str(n))
        finally:
            os.environ["PDF_TO_RAG_REGISTRY"] = old
        history = record(root)["history"]
        self.assertEqual(len(history), prov.HISTORY_MAX)
        self.assertEqual((history[0]["detail"], history[-1]["detail"]), ("5", str(prov.HISTORY_MAX + 4)))


if __name__ == "__main__":
    unittest.main()
