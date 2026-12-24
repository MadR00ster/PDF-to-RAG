"""mcp_server.py --install: from an index to an entry VS Code's Copilot starts."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _support import PY, SCRIPTS, WS, load_script  # noqa: E402

SERVER = SCRIPTS / "mcp_server.py"


class InstallTest(unittest.TestCase):
    """Each test has a home folder of its own. The environment the server would
    download is stood in for by this Python, which has the SDK already; test_60
    alone makes a real one."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.config = self.home / ".copilot" / "mcp-config.json"
        self.db = WS.index().resolve()

    def env(self) -> dict:
        drop = ("COPILOT_HOME", "PDF_TO_RAG_DB", "PDF_TO_RAG_LOG")
        return {**{k: v for k, v in os.environ.items() if k not in drop},
                "HOME": str(self.home), "USERPROFILE": str(self.home)}

    def served(self, *args: str, python: str = PY, flags: tuple = ()) -> subprocess.CompletedProcess:
        return subprocess.run([python, *flags, str(SERVER), "--db", str(self.db), *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=self.env(), stdin=subprocess.DEVNULL, timeout=600)

    def module(self):
        """The script loaded here, with this test's home and no real environments."""
        server = load_script("mcp_server")
        server.ENVS = self.home / ".pdf-to-rag"
        server.copilot_config = lambda: self.config
        server.made = []

        def make_env() -> Path:
            server.made.append(server.ENVS / f"env-{len(server.made) + 1}")
            return Path(PY)
        server.make_env = make_env
        server.find_env = lambda: Path(PY) if server.made else None
        return server

    def servers(self) -> dict:
        return json.loads(self.config.read_text(encoding="utf-8"))["mcpServers"]

    def test_60_a_real_install_works_from_a_python_without_the_sdk(self):
        """The whole of it: the environment made and filled by pip, the server
        started through the entry, and `python mcp_server.py` afterwards finding
        its way there from a Python that has no SDK."""
        r = self.served("--install", flags=("-S",))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("The server answers: 10 tools", r.stdout)
        ((name, entry),) = self.servers().items()
        self.assertTrue(name.endswith("-docs"), name)
        self.assertEqual((entry["type"], entry["tools"]), ("stdio", ["*"]))
        self.assertEqual(entry["args"], [str(SERVER), "--db", str(self.db)])
        self.assertIn(self.home / ".pdf-to-rag", Path(entry["command"]).parents)

        hello = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}
        proc = subprocess.Popen([PY, "-S", str(SERVER), "--db", str(self.db)], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                                env=self.env())
        try:
            proc.stdin.write(json.dumps(hello) + "\n")
            proc.stdin.flush()
            self.assertTrue(json.loads(proc.stdout.readline())["result"]["serverInfo"]["name"])
        finally:
            proc.stdin.close()
            proc.wait(30)
            proc.stdout.close()

        # Again: the same environment and the same one entry.
        r = self.served("--install", flags=("-S",))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("Making a Python environment", r.stdout)
        self.assertEqual(self.servers(), {name: entry})

    def test_60b_the_rest_of_the_config_is_left_as_it_is(self):
        server = self.module()
        self.config.parent.mkdir()
        other = {"type": "http", "url": "https://example.com/mcp", "headers": {"X": "é"}}
        mine = {"type": "stdio", "command": "python", "args": ["old.py", "--db", str(self.db)],
                "env": {"PDF_TO_RAG_LOG": "calls.jsonl"}, "tools": ["search_docs"]}
        self.config.write_text(json.dumps({"note": 1, "mcpServers": {"other": other, "my name": mine}}), encoding="utf-8")
        if os.name != "nt":
            self.config.chmod(0o600)
        self.assertEqual(server.install(self.db, upgrade=False), 0)
        after = json.loads(self.config.read_text(encoding="utf-8"))
        self.assertEqual((after["note"], after["mcpServers"]["other"]), (1, other))
        self.assertEqual(after["mcpServers"]["my name"], {**mine, "command": PY, "args": [str(SERVER), "--db", str(self.db)]})
        self.assertEqual(len(after["mcpServers"]), 2)
        if os.name != "nt":
            self.assertEqual(self.config.stat().st_mode & 0o777, 0o600)
        self.assertEqual([p.name for p in self.config.parent.iterdir()], [self.config.name], "a temporary file was left")

        self.assertEqual(server.uninstall(self.db), 0)
        self.assertEqual(self.servers(), {"other": other})
        self.assertEqual(server.uninstall(self.db), 0)

    def test_60c_an_upgrade_makes_a_new_environment_and_moves_every_corpus_to_it(self):
        """Never in place: a running server holds the old one's files open."""
        server = self.module()
        self.config.parent.mkdir()
        old = str(server.ENVS / "env-0" / "bin" / "python")
        self.config.write_text(json.dumps({"mcpServers": {
            "second-corpus": {"command": old, "args": ["s.py", "--db", "elsewhere.sqlite3"]},
            "not-ours": {"command": "node", "args": []}}}), encoding="utf-8")
        server.install(self.db, upgrade=False)
        self.assertEqual(self.servers()["second-corpus"]["command"], old, "an install moved another corpus")
        server.install(self.db, upgrade=False)
        self.assertEqual(len(server.made), 1, "a second install did not reuse the environment")
        server.install(self.db, upgrade=True)
        self.assertEqual(len(server.made), 2)
        self.assertEqual(self.servers()["second-corpus"]["command"], PY)
        self.assertEqual(self.servers()["not-ours"]["command"], "node")

    def test_60d_what_cannot_be_installed_changes_nothing(self):
        self.config.parent.mkdir()
        for text in ("{broken", "[]", '{"mcpServers": []}'):
            self.config.write_text(text, encoding="utf-8")
            r = self.served("--install")
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertIn("not changed", r.stderr)
            self.assertEqual(self.config.read_text(encoding="utf-8"), text)
        self.config.unlink()
        self.db = self.home / "none.sqlite3"
        r = self.served("--install")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("no index", r.stderr)
        self.assertFalse((self.home / ".pdf-to-rag").exists(), "an environment was made for nothing")

        # A server that does not answer is not registered.
        server = self.module()
        server.ENTRY_CHECK = "raise SystemExit('no answer')"
        with self.assertRaisesRegex(ValueError, "nothing was registered"):
            server.install(WS.index(), upgrade=False)
        self.assertFalse(self.config.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
