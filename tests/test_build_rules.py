#!/usr/bin/env python3
"""Regression tests for scripts/build_rules.py (404, 200 empty, atomic preservation)."""

from __future__ import annotations

import contextlib
import hashlib
import io
import sys
import tempfile
import threading
import unittest
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_rules  # noqa: E402


RULE_FILES = ("apple-ai.list", "claude.list", "openai.list", "gemini.list", "muse.list")


def _make_handler(routes: dict[str, tuple[int, str]]):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            status, body = routes.get(self.path, (404, "Not Found"))
            payload = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

    return Handler


@contextlib.contextmanager
def local_upstream_server(routes: dict[str, tuple[int, str]]):
    server = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(routes))
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield {name: f"http://127.0.0.1:{port}/{name}" for name in build_rules.UPSTREAMS}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def default_valid_routes() -> dict[str, tuple[int, str]]:
    return {
        "/skk_apple_ai": (200, "DOMAIN,guzzoni.apple.com\nDOMAIN-SUFFIX,smoot.apple.com\n"),
        "/roc_apple_ai": (
            200,
            "DOMAIN,apps.mzstatic.com\nDOMAIN,ls.apple.com\nDOMAIN-KEYWORD,siri\nDOMAIN,apple-ai-new.example.com\n",
        ),
        "/skk_ai": (
            200,
            "DOMAIN-SUFFIX,claude.ai\nDOMAIN-SUFFIX,openai.com\nDOMAIN-SUFFIX,gemini.google.com\nDOMAIN-SUFFIX,meta.ai\nDOMAIN,hatch.ecto1.ai\n",
        ),
        "/bm7_claude": (200, "DOMAIN-SUFFIX,anthropic.com\nDOMAIN,claude-extra.example.com\n"),
        "/bm7_openai": (
            200,
            "DOMAIN-SUFFIX,stripe.com\nDOMAIN-SUFFIX,openai.com\nDOMAIN,openai-extra.example.com\n",
        ),
        "/bm7_gemini": (
            200,
            "DOMAIN,apis.google.com\nDOMAIN-SUFFIX,gemini.google.com\nDOMAIN,gemini-extra.example.com\n",
        ),
    }


class TestBuildRulesSafety(unittest.TestCase):
    def _seed_rules_dir(self, rules_dir: Path) -> dict[str, str]:
        hashes: dict[str, str] = {}
        for filename in RULE_FILES:
            content = f"# sentinel existing rule file: {filename}\nDOMAIN,sentinel-{filename}\n"
            path = rules_dir / filename
            path.write_text(content, encoding="utf-8")
            hashes[filename] = hashlib.sha256(path.read_bytes()).hexdigest()
        return hashes

    def _snapshot_hashes(self, rules_dir: Path) -> dict[str, str]:
        return {
            filename: hashlib.sha256((rules_dir / filename).read_bytes()).hexdigest()
            for filename in RULE_FILES
        }

    def test_upstream_http_404_aborts_and_preserves_existing_rules(self) -> None:
        routes = default_valid_routes()
        routes["/bm7_claude"] = (404, "404: Not Found")

        with tempfile.TemporaryDirectory() as tmpdir, local_upstream_server(routes) as upstreams:
            rules_dir = Path(tmpdir) / "rules"
            rules_dir.mkdir()
            before = self._seed_rules_dir(rules_dir)

            with (
                mock.patch.object(build_rules, "UPSTREAMS", upstreams),
                mock.patch.object(build_rules, "RULES_DIR", rules_dir),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    build_rules.main()

            self.assertEqual(ctx.exception.code, 404)
            self.assertEqual(self._snapshot_hashes(rules_dir), before)

    def test_upstream_http_200_empty_aborts_and_preserves_existing_rules(self) -> None:
        routes = default_valid_routes()
        routes["/roc_apple_ai"] = (200, "")

        with tempfile.TemporaryDirectory() as tmpdir, local_upstream_server(routes) as upstreams:
            rules_dir = Path(tmpdir) / "rules"
            rules_dir.mkdir()
            before = self._seed_rules_dir(rules_dir)

            stderr = io.StringIO()
            with (
                mock.patch.object(build_rules, "UPSTREAMS", upstreams),
                mock.patch.object(build_rules, "RULES_DIR", rules_dir),
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(stderr),
            ):
                rc = build_rules.main()

            self.assertEqual(rc, 1)
            self.assertIn("roc_apple_ai", stderr.getvalue())
            self.assertIn("0 valid rules", stderr.getvalue())
            self.assertEqual(self._snapshot_hashes(rules_dir), before)

    def test_upstream_http_200_comments_or_denylist_only_aborts_and_preserves_rules(self) -> None:
        routes = default_valid_routes()
        routes["/bm7_openai"] = (
            200,
            "# upstream wiped\n; only comments and denylisted entries remain\nDOMAIN-SUFFIX,stripe.com\n",
        )

        with tempfile.TemporaryDirectory() as tmpdir, local_upstream_server(routes) as upstreams:
            rules_dir = Path(tmpdir) / "rules"
            rules_dir.mkdir()
            before = self._seed_rules_dir(rules_dir)

            stderr = io.StringIO()
            with (
                mock.patch.object(build_rules, "UPSTREAMS", upstreams),
                mock.patch.object(build_rules, "RULES_DIR", rules_dir),
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(stderr),
            ):
                rc = build_rules.main()

            self.assertEqual(rc, 1)
            self.assertIn("bm7_openai", stderr.getvalue())
            self.assertEqual(self._snapshot_hashes(rules_dir), before)

    def test_min_counts_failure_does_not_partially_overwrite_existing_rules(self) -> None:
        routes = default_valid_routes()
        strict_mins = dict(build_rules.MIN_COUNTS)
        strict_mins["gemini"] = 999

        with tempfile.TemporaryDirectory() as tmpdir, local_upstream_server(routes) as upstreams:
            rules_dir = Path(tmpdir) / "rules"
            rules_dir.mkdir()
            before = self._seed_rules_dir(rules_dir)

            stderr = io.StringIO()
            with (
                mock.patch.object(build_rules, "UPSTREAMS", upstreams),
                mock.patch.object(build_rules, "RULES_DIR", rules_dir),
                mock.patch.object(build_rules, "MIN_COUNTS", strict_mins),
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(stderr),
            ):
                rc = build_rules.main()

            self.assertEqual(rc, 1)
            self.assertIn("gemini", stderr.getvalue())
            self.assertEqual(self._snapshot_hashes(rules_dir), before)

    def test_valid_upstreams_write_filtered_rules_and_strip_denylist(self) -> None:
        routes = default_valid_routes()

        with tempfile.TemporaryDirectory() as tmpdir, local_upstream_server(routes) as upstreams:
            rules_dir = Path(tmpdir) / "rules"
            rules_dir.mkdir()
            self._seed_rules_dir(rules_dir)

            with (
                mock.patch.object(build_rules, "UPSTREAMS", upstreams),
                mock.patch.object(build_rules, "RULES_DIR", rules_dir),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                rc = build_rules.main()

            self.assertEqual(rc, 0)

            def rule_lines(filename: str) -> set[str]:
                text = (rules_dir / filename).read_text(encoding="utf-8")
                return {line for line in text.splitlines() if line and not line.startswith("#")}

            apple_rules = rule_lines("apple-ai.list")
            openai_rules = rule_lines("openai.list")
            gemini_rules = rule_lines("gemini.list")
            claude_rules = rule_lines("claude.list")
            muse_rules = rule_lines("muse.list")

            self.assertIn("DOMAIN,apple-ai-new.example.com", apple_rules)
            self.assertFalse(any("apps.mzstatic.com" in r for r in apple_rules))
            self.assertNotIn("DOMAIN-KEYWORD,siri", apple_rules)

            self.assertIn("DOMAIN,openai-extra.example.com", openai_rules)
            self.assertFalse(any("stripe.com" in r for r in openai_rules))

            self.assertIn("DOMAIN,gemini-extra.example.com", gemini_rules)
            self.assertFalse(any("apis.google.com" in r for r in gemini_rules))

            self.assertIn("DOMAIN,claude-extra.example.com", claude_rules)

            self.assertIn("DOMAIN-SUFFIX,atmeta.com", muse_rules)
            self.assertIn("DOMAIN-SUFFIX,hatch.club", muse_rules)
            self.assertIn("DOMAIN-SUFFIX,llama.com", muse_rules)
            self.assertIn("DOMAIN-SUFFIX,muse.ai", muse_rules)
            self.assertIn("DOMAIN-SUFFIX,ecto1.ai", muse_rules)
            self.assertIn("DOMAIN-SUFFIX,metaaivm.com", muse_rules)
            self.assertIn("DOMAIN-SUFFIX,metaaiusercontent.com", muse_rules)
            self.assertIn("DOMAIN-SUFFIX,meta.ai", muse_rules)
            self.assertIn("DOMAIN-SUFFIX,meta.com", muse_rules)
            self.assertNotIn("DOMAIN,hatch.ecto1.ai", muse_rules)  # collapsed under DOMAIN-SUFFIX,ecto1.ai


if __name__ == "__main__":
    unittest.main()
