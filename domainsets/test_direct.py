"""Offline regression tests. No live service or device is used."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import update_direct as mirror


class DirectTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "direct.txt"
        self.old = b".cn\n.qq.com\n.servicewechat.com\n.hunliji.com\n.ddnsto.com\n.kooldns.com\n.jd.com\n.baidu.com\n.a.example\n.b.example\n"
        self.path.write_bytes(self.old)
        minimum = patch.object(mirror, "MINIMUM", 9)
        minimum.start()
        self.addCleanup(minimum.stop)

    def attempt(self, data, code="200"):
        def curl(args, **kwargs):
            Path(args[args.index("--output") + 1]).write_bytes(data)
            return code

        with patch.object(subprocess, "check_output", side_effect=curl):
            return mirror.update(self.path)

    def reject(self, data, code="200"):
        with self.assertRaises(ValueError):
            self.attempt(data, code)
        self.assertEqual(self.path.read_bytes(), self.old)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_http(self):
        for code in ("404", "500", "302", "206"):
            self.reject(self.old, code)

    def test_offline(self):
        with patch.object(subprocess, "check_output", side_effect=subprocess.CalledProcessError(28, "curl")):
            with self.assertRaises(subprocess.CalledProcessError):
                mirror.update(self.path)
        self.assertEqual(self.path.read_bytes(), self.old)

    def test_empty_and_small(self):
        self.reject(b"")
        self.reject(self.old.split(b".a.example")[0])

    def test_count_and_replacement(self):
        self.reject(self.old + b".c.example\n.d.example\n")
        self.reject(self.old.replace(b"a.example", b"c.example").replace(b"b.example", b"d.example"))

    def test_format(self):
        for entry in (b"<html>", b"*.example", b"bad..test",
                      b"DOMAIN,example.com,DIRECT", b"127.0.0.1", b"x\x00.example", b".org"):
            self.reject(self.old.replace(b".a.example", entry))

    def test_duplicates_removed(self):
        duplicated = self.old + b".b.example\n"
        self.assertFalse(self.attempt(duplicated))
        self.assertEqual(self.path.read_bytes(), self.old)

    def test_required(self):
        for suffix in (b".cn", b".servicewechat.com", b".hunliji.com", b".ddnsto.com"):
            self.reject(self.old.replace(suffix + b"\n", b".other.test\n"))

    def test_protected(self):
        for entry in (b".openai.com", b"chatgpt.com", b".google.com", b".github.com",
                      b"raw.githubusercontent.com", b".com"):
            self.reject(self.old.replace(b".a.example", entry))

    def test_exact_and_suffix(self):
        self.assertFalse(mirror.matches({"a.example"}, "sub.a.example"))
        self.assertTrue(mirror.matches({".a.example"}, "sub.a.example"))
        self.assertTrue(mirror.matches({".a.example"}, "a.example"))
        self.assertFalse(mirror.matches({".a.example"}, "nota.example"))

    def test_update_and_no_change(self):
        self.assertFalse(self.attempt(self.old))
        edited = self.old + b".new.example\n"
        self.assertTrue(self.attempt(edited))
        self.assertEqual(self.path.read_bytes(), edited)


if __name__ == "__main__":
    unittest.main()
