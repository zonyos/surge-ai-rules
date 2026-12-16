#!/usr/bin/env python3
"""Fetch upstream Surge AI rulesets, filter collateral entries, and generate 4 clean .list files."""

from __future__ import annotations

import os
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES_DIR = ROOT / "rules"

UPSTREAMS: dict[str, str] = {
    "skk_apple_ai": "https://ruleset.skk.moe/List/non_ip/apple_intelligence.conf",
    "roc_apple_ai": "https://raw.githubusercontent.com/RocM301/Apple-Rule/refs/heads/main/Apple-AI.list",
    "skk_ai": "https://ruleset.skk.moe/List/non_ip/ai.conf",
    "bm7_claude": "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/Claude/Claude.list",
    "bm7_openai": "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/OpenAI/OpenAI.list",
    "bm7_gemini": "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/Gemini/Gemini.list",
}

ALLOWED_TYPES = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"}

# Collateral / overbroad / watermark entries explicitly excluded from all generated lists.
DENYLIST_VALUES = {
    # Sukka watermark
    "7h15.rul353t.1s.m4d3.by.sukk4w.skk.moe",
    # Unrelated Apple services in RocM301
    "apps.mzstatic.com",
    "ls.apple.com",
    "wps.apple.com",
    # Overbroad keywords
    "siri",
    "colab",
    "developerprofiles",
    # Unrelated global third-party SaaS / analytics / payment / auth in blackmatrix7 OpenAI
    "stripe.com",
    "auth0.com",
    "sentry.io",
    "intercom.io",
    "intercomcdn.com",
    "algolia.net",
    "segment.io",
    "launchdarkly.com",
    "identrust.com",
    "observeit.net",
    "featuregates.org",
    "api.statsig.com",
    "events.statsigapi.net",
    "client-api.arkoselabs.com",
    "browser-intake-datadoghq.com",
    "static.cloudflareinsights.com",
    # Overbroad Google shared API domain in blackmatrix7 Gemini
    "apis.google.com",
}

# Pinned baseline rules guaranteed to remain in each list.
PINNED: dict[str, list[tuple[str, str]]] = {
    "apple-ai": [
        ("DOMAIN", "cp4.cloudflare.com"),
        ("DOMAIN", "gspe1-ssl.ls.apple.com"),
        ("DOMAIN", "guzzoni.apple.com"),
        ("DOMAIN", "gateway.icloud.com"),
        ("DOMAIN", "mask.icloud.com"),
        ("DOMAIN", "mask-h2.icloud.com"),
        ("DOMAIN", "mask-api.icloud.com"),
        ("DOMAIN", "mask.apple-dns.net"),
        ("DOMAIN", "mask-t.apple-dns.net"),
        ("DOMAIN", "mask-api.fe.apple-dns.net"),
        ("DOMAIN-SUFFIX", "apple-relay.apple.com"),
        ("DOMAIN-SUFFIX", "apple-relay.cloudflare.com"),
        ("DOMAIN-SUFFIX", "apple-relay.fastly-edge.com"),
        ("DOMAIN-SUFFIX", "apple-relay.mask.apple-dns.net"),
        ("DOMAIN-SUFFIX", "smoot.apple.com"),
    ],
    "claude": [
        ("DOMAIN", "anthropic.auth0.com"),
        ("DOMAIN", "servd-anthropic-website.b-cdn.net"),
        ("DOMAIN", "cdn.usefathom.com"),
        ("DOMAIN-SUFFIX", "anthropic.com"),
        ("DOMAIN-SUFFIX", "claude.ai"),
        ("DOMAIN-SUFFIX", "claude.com"),
        ("DOMAIN-SUFFIX", "claude.site"),
        ("DOMAIN-SUFFIX", "claudeusercontent.com"),
        ("DOMAIN-SUFFIX", "clau.de"),
        ("DOMAIN-SUFFIX", "claude.gg"),
        ("DOMAIN-SUFFIX", "claudemcpclient.com"),
    ],
    "openai": [
        ("DOMAIN", "openai-api.arkoselabs.com"),
        ("DOMAIN", "chat.openai.com.cdn.cloudflare.net"),
        ("DOMAIN", "openaiapi-site.azureedge.net"),
        ("DOMAIN", "openaicom-api-bdcpf8c6d2e9atf6.z01.azurefd.net"),
        ("DOMAIN", "openaicomproductionae4b.blob.core.windows.net"),
        ("DOMAIN", "production-openaicom-storage.azureedge.net"),
        ("DOMAIN", "openaicom.imgix.net"),
        ("DOMAIN-SUFFIX", "openai.com"),
        ("DOMAIN-SUFFIX", "chatgpt.com"),
        ("DOMAIN-SUFFIX", "chatgpt.site"),
        ("DOMAIN-SUFFIX", "chat.com"),
        ("DOMAIN-SUFFIX", "sora.com"),
        ("DOMAIN-SUFFIX", "oaistatic.com"),
        ("DOMAIN-SUFFIX", "oaiusercontent.com"),
        ("DOMAIN-SUFFIX", "ai.com"),
        ("DOMAIN-SUFFIX", "chatgpt.livekit.cloud"),
        ("DOMAIN-SUFFIX", "host.livekit.cloud"),
        ("DOMAIN-SUFFIX", "turn.livekit.cloud"),
        ("DOMAIN-KEYWORD", "openai"),
    ],
    "gemini": [
        ("DOMAIN", "antigravity-unleash.goog"),
        ("DOMAIN", "daily-cloudcode-pa.googleapis.com"),
        ("DOMAIN", "daily-cloudcode-pa.sandbox.googleapis.com"),
        ("DOMAIN", "aicode.googleapis.com"),
        ("DOMAIN", "aida.googleapis.com"),
        ("DOMAIN", "aisandbox-pa.googleapis.com"),
        ("DOMAIN", "robinfrontend-pa.googleapis.com"),
        ("DOMAIN", "alkalicore-pa.clients6.google.com"),
        ("DOMAIN", "alkalimakersuite-pa.clients6.google.com"),
        ("DOMAIN", "aiplatform.googleapis.com"),
        ("DOMAIN-SUFFIX", "antigravity.google"),
        ("DOMAIN-SUFFIX", "antigravity.google.com"),
        ("DOMAIN-SUFFIX", "cloudcode-pa.googleapis.com"),
        ("DOMAIN-SUFFIX", "gemini.google.com"),
        ("DOMAIN-SUFFIX", "gemini.google"),
        ("DOMAIN-SUFFIX", "aistudio.google.com"),
        ("DOMAIN-SUFFIX", "makersuite.google.com"),
        ("DOMAIN-SUFFIX", "ai.google.dev"),
        ("DOMAIN-SUFFIX", "generativelanguage.googleapis.com"),
        ("DOMAIN-SUFFIX", "generativeai.google"),
        ("DOMAIN-SUFFIX", "bard.google.com"),
        ("DOMAIN-SUFFIX", "deepmind.com"),
        ("DOMAIN-SUFFIX", "deepmind.google"),
        ("DOMAIN-SUFFIX", "notebooklm.google.com"),
        ("DOMAIN-SUFFIX", "notebooklm.google"),
        ("DOMAIN-SUFFIX", "jules.google.com"),
        ("DOMAIN-SUFFIX", "geller-pa.googleapis.com"),
        ("DOMAIN-SUFFIX", "proactivebackend-pa.googleapis.com"),
    ],
    "muse": [
        ("DOMAIN-SUFFIX", "atmeta.com"),
        ("DOMAIN-SUFFIX", "ecto1.ai"),
        ("DOMAIN-SUFFIX", "hatch.club"),
        ("DOMAIN-SUFFIX", "llama.com"),
        ("DOMAIN-SUFFIX", "meta.ai"),
        ("DOMAIN-SUFFIX", "meta.com"),
        ("DOMAIN-SUFFIX", "metaaivm.com"),
        ("DOMAIN-SUFFIX", "metaaiusercontent.com"),
        ("DOMAIN-SUFFIX", "muse.ai"),
        ("DOMAIN-SUFFIX", "museai.com"),
    ],
}

MIN_COUNTS = {
    "apple-ai": 12,
    "claude": 10,
    "openai": 15,
    "gemini": 20,
    "muse": 10,
}

HEADERS = {
    "apple-ai": (
        "# Surge Ruleset: Apple Intelligence + Siri ChatGPT Extension\n"
        "# Auto-generated from skk.moe/apple_intelligence.conf + filtered RocM301/Apple-AI.list\n"
        "# Excludes unrelated App Store CDN (apps.mzstatic.com), location (ls/wps.apple.com), and broad 'siri' keyword.\n"
    ),
    "claude": (
        "# Surge Ruleset: Claude / Anthropic\n"
        "# Auto-generated from blackmatrix7/Claude.list + skk.moe/ai.conf (Claude entries) + official Anthropic domains.\n"
        "# Note: Anthropic IPv4 CIDR (160.79.104.0/21) stays in the main profile's IP rule section with no-resolve.\n"
    ),
    "openai": (
        "# Surge Ruleset: OpenAI / ChatGPT / Sora / Voice\n"
        "# Auto-generated from filtered blackmatrix7/OpenAI.list + skk.moe/ai.conf (OpenAI entries).\n"
        "# Excludes collateral global SaaS domains (stripe, auth0, sentry, intercom, algolia, segment) and Vultr ASN.\n"
    ),
    "gemini": (
        "# Surge Ruleset: Google Gemini / Antigravity / AI Studio / NotebookLM / Cloud Code Assist\n"
        "# Auto-generated from filtered blackmatrix7/Gemini.list + skk.moe/ai.conf (Google AI entries).\n"
        "# Excludes broad shared Google domains (apis.google.com, colab, developerprofiles).\n"
    ),
    "muse": (
        "# Surge Ruleset: Meta Muse / Meta AI\n"
        "# Auto-generated from skk.moe/ai.conf (Meta AI / Muse entries) + curated Muse/Meta AI domains.\n"
        "# Covers Muse app, Secure VM (metaaivm.com), sandbox/routing (ecto1.ai), assets (metaaiusercontent.com), and Meta auth (meta.com).\n"
    ),
}


def fetch_text(url: str) -> str:
    # Prefer curl when available (handles macOS Keychain & Linux CA cleanly); fallback to urllib.
    try:
        proc = subprocess.run(
            ["curl", "-fsSL", "--retry", "3", "--max-time", "20", url],
            capture_output=True,
            text=True,
            check=True,
        )
        return proc.stdout
    except (FileNotFoundError, subprocess.CalledProcessError):
        req = urllib.request.Request(url, headers={"User-Agent": "surge-ai-rules-builder/1.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read().decode("utf-8")


def parse_rules(text: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 2:
            continue
        rtype = parts[0].upper()
        val = parts[1].lower()
        if rtype not in ALLOWED_TYPES:
            continue
        if val in DENYLIST_VALUES:
            continue
        out.append((rtype, val))
    return out


def classify_skk_ai(rule: tuple[str, str]) -> str | None:
    rtype, val = rule
    if any(k in val for k in ("anthropic", "claude", "clau.de")):
        return "claude"
    if any(
        k in val
        for k in ("openai", "chatgpt", "oaistatic", "oaiusercontent")
    ) or val in {"chat.com", "sora.com", "ai.com"}:
        return "openai"
    if any(
        k in val
        for k in (
            "gemini",
            "antigravity",
            "aistudio",
            "makersuite",
            "deepmind",
            "bard.google",
            "generativeai",
            "generativelanguage",
            "notebooklm",
            "jules.google",
            "cloudcode-pa",
            "aicode.googleapis",
            "aida.googleapis",
            "aisandbox-pa",
            "geller-pa",
            "proactivebackend-pa",
            "robinfrontend-pa",
            "alkali",
            "ai.google.dev",
            "aiplatform.googleapis",
        )
    ):
        return "gemini"
    if (
        any(
            k in val
            for k in (
                "ecto1.ai",
                "hatch.club",
                "museai.com",
                "metaaivm.com",
                "metaaiusercontent.com",
                "llama.com",
                "atmeta.com",
            )
        )
        or val in {"muse.ai", "meta.ai"}
        or val.endswith(".muse.ai")
        or val.endswith(".meta.ai")
    ):
        return "muse"
    return None


def normalize_rules(rules: list[tuple[str, str]]) -> list[tuple[str, str]]:
    # Deduplicate and collapse exact DOMAIN into DOMAIN-SUFFIX when both exist,
    # or drop DOMAIN / DOMAIN-SUFFIX already covered by a parent DOMAIN-SUFFIX.
    cleaned = {(rt, v) for rt, v in rules if rt in ALLOWED_TYPES and v not in DENYLIST_VALUES}
    suffixes = {v for rt, v in cleaned if rt == "DOMAIN-SUFFIX"}

    # Remove redundant child suffixes when parent suffix already exists.
    minimal_suffixes = set()
    for s in suffixes:
        parts = s.split(".")
        covered_by_parent = any(".".join(parts[i:]) in suffixes for i in range(1, len(parts)))
        if not covered_by_parent:
            minimal_suffixes.add(s)

    final: set[tuple[str, str]] = set()
    for s in minimal_suffixes:
        final.add(("DOMAIN-SUFFIX", s))

    for rt, v in cleaned:
        if rt == "DOMAIN":
            parts = v.split(".")
            covered = v in minimal_suffixes or any(
                ".".join(parts[i:]) in minimal_suffixes for i in range(1, len(parts))
            )
            if not covered:
                final.add((rt, v))
        elif rt == "DOMAIN-KEYWORD":
            final.add((rt, v))

    order = {"DOMAIN": 0, "DOMAIN-SUFFIX": 1, "DOMAIN-KEYWORD": 2}
    return sorted(final, key=lambda x: (order[x[0]], x[1]))


def main() -> int:
    fetched: dict[str, list[tuple[str, str]]] = {}
    for name, url in UPSTREAMS.items():
        text = fetch_text(url)
        rules = parse_rules(text)
        if not rules:
            print(
                f"[ERROR] upstream '{name}' ({url}) returned 0 valid rules; aborting to preserve existing rules.",
                file=sys.stderr,
            )
            return 1
        fetched[name] = rules
        print(f"[fetch] {name}: {len(rules)} candidate rules")

    buckets: dict[str, list[tuple[str, str]]] = {
        k: list(v) for k, v in PINNED.items()
    }

    buckets["apple-ai"].extend(fetched["skk_apple_ai"])
    buckets["apple-ai"].extend(fetched["roc_apple_ai"])
    buckets["claude"].extend(fetched["bm7_claude"])
    buckets["openai"].extend(fetched["bm7_openai"])
    buckets["gemini"].extend(fetched["bm7_gemini"])

    for rule in fetched["skk_ai"]:
        target = classify_skk_ai(rule)
        if target:
            buckets[target].append(rule)

    rendered: dict[str, tuple[int, str]] = {}
    for name, raw_rules in buckets.items():
        norm = normalize_rules(raw_rules)
        if len(norm) < MIN_COUNTS[name]:
            print(
                f"[ERROR] {name} produced only {len(norm)} rules (min {MIN_COUNTS[name]}); aborting.",
                file=sys.stderr,
            )
            return 1
        body = HEADERS[name] + "\n" + "\n".join(f"{rt},{v}" for rt, v in norm) + "\n"
        rendered[name] = (len(norm), body)

    RULES_DIR.mkdir(parents=True, exist_ok=True)
    for name, (count, body) in rendered.items():
        out_path = RULES_DIR / f"{name}.list"
        out_path.write_text(body, encoding="utf-8")
        display_path = out_path.relative_to(ROOT) if out_path.is_relative_to(ROOT) else out_path
        print(f"[write] {display_path}: {count} rules")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
