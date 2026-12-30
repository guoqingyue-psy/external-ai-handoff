"""Offline synthetic checks only. No access to real data or repository remotes."""
import contextlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import inventory, relay


class LocalFiles(unittest.TestCase):
    def test_no_names_and_no_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = base / "fake"
            root.mkdir()
            (root / "nested").mkdir()
            a = root / "nested" / ("private_label." + "CNT")
            b = root / "private_label.unrecognized"
            a.write_bytes(b"dummy")
            b.touch()
            outside = base / "external"
            outside.mkdir()
            (outside / "not_to_count.csv").touch()
            try:
                (root / "link").symlink_to(outside, target_is_directory=True)
            except OSError:
                pass
            capture = io.StringIO()
            with patch.dict(os.environ, ERP_DATA_ROOT=str(root)), contextlib.redirect_stdout(capture):
                self.assertEqual(inventory.main(), 0)
            content = capture.getvalue()
            self.assertNotIn(str(root), content)
            self.assertNotIn("private_label", content)
            self.assertNotIn("unrecognized", content)
            self.assertNotIn("csv", content)
            self.assertIn("cnt\t1", content)
            self.assertIn("other\t1", content)
            self.assertEqual(a.read_bytes(), b"dummy")

    def test_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            repo = base / "repo"
            nested = repo / "raw"
            nested.mkdir(parents=True)
            for invalid in (repo, nested, base, Path(base.anchor), base / "absent"):
                self.assertFalse(inventory.root_allowed(invalid, repo))
            with patch.dict(os.environ, ERP_DATA_ROOT=""), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(inventory.main(), 2)


class Handoff(unittest.TestCase):
    def test_revision_and_base(self):
        source = (relay.ROOT / "HANDOFF.md").read_text(encoding="utf-8")
        n = relay.number(source)
        head = "a" * 40
        new = source.replace(f"ERP-{n:04d}", f"ERP-{n+1:04d}", 1)
        new = new.replace(relay.field(source, "基于提交"), head[:12], 1)
        with self.assertRaises(relay.Stop):
            relay.validate_note(source, new, head)
        new = new.replace("## 本轮完成与核查", "## 本轮完成与核查\n\n模拟检查。", 1)
        relay.validate_note(source, new, head)
        with self.assertRaises(relay.Stop):
            relay.validate_note(source, new, "b" * 40)
        with self.assertRaises(relay.Stop):
            relay.validate_note(source, source, head)

    def test_allowed_files(self):
        for path in ("HANDOFF.md", "src/events.py", "tools/inventory.py", "tests/test_tools.py"):
            self.assertTrue(relay.allowed(path))
        for path in ("results/output.csv", ".env", "src/config.py", "tools/local_params.py",
                     "logs/session.txt", "raw/" + "file." + "cnt", "tools/a/b.py"):
            self.assertFalse(relay.allowed(path))

    def test_warning_patterns(self):
        for example in ("/" + "home/" + "example", "D" + ":\\example",
                        "fake" + "@example.org", "ghp" + "_" + "x" * 28,
                        "sub-" + "019", "record." + "edat2"):
            self.assertIsNotNone(relay.RISK.search(example))
        self.assertIsNone(relay.RISK.search("https://github.com/" + relay.REPO))

    def test_wrong_branch(self):
        with patch.object(relay, "git", return_value="main"), self.assertRaises(relay.Stop):
            relay.validate_origin()


if __name__ == "__main__":
    unittest.main()
