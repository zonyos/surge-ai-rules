# surge-ai-rules

Automated, filtered Surge rulesets for 5 independent AI policy groups:

- **`rules/apple-ai.list`** — Apple Intelligence, Private Cloud Compute, Siri & iPhone ChatGPT Extension (excludes unrelated App Store CDN `apps.mzstatic.com`, location `ls/wps.apple.com`, and broad `siri` keyword)
- **`rules/claude.list`** — Anthropic / Claude Web, App, API, Console, Claude Code, Artifacts, Bridge & MCP
- **`rules/openai.list`** — OpenAI / ChatGPT / Sora / Voice LiveKit (excludes collateral third-party SaaS domains such as `stripe.com`, `auth0.com`, `sentry.io`, and Vultr ASN)
- **`rules/gemini.list`** — Google Gemini, Antigravity, Cloud Code Assist, AI Studio, NotebookLM, Jules & DeepMind (excludes broad shared `apis.google.com` / `colab`)
- **`rules/muse.list`** — Meta Muse / Meta AI (Muse app, Secure VM `metaaivm.com`, routing `ecto1.ai`, assets `metaaiusercontent.com`, and Meta auth `meta.com`)

## Raw URLs for Surge `[Rule]`

```ini
RULE-SET,https://raw.githubusercontent.com/zonyos/surge-ai-rules/main/rules/apple-ai.list,"🍎 Apple AI",extended-matching
RULE-SET,https://raw.githubusercontent.com/zonyos/surge-ai-rules/main/rules/claude.list,"🧲 Claude"
RULE-SET,https://raw.githubusercontent.com/zonyos/surge-ai-rules/main/rules/openai.list,"🧲 OpenAI"
RULE-SET,https://raw.githubusercontent.com/zonyos/surge-ai-rules/main/rules/gemini.list,"🧲 Gemini"
RULE-SET,https://raw.githubusercontent.com/zonyos/surge-ai-rules/main/rules/muse.list,"🧲 Muse"
```

## Mihomo example

[View the configuration fragment](examples/mihomo.yaml). It uses the same five lists as Surge with `behavior: classical` and `format: text`. The lists refresh daily. Node updates are independent.

All group names, aliases and service assignments below are fictional.

| Group | Example use | Order |
| --- | --- | --- |
| `General` | Optional default | Alpha → Bravo |
| `Pool-A` | ChatGPT, Claude | Charlie → Delta |
| `Pool-B` | Apple Intelligence, Gemini, Muse | Echo → Foxtrot |

1. Merge the four sections into your existing profile. Reuse your proxy provider or supply a local provider file. Replace the fictional node aliases in each filter with your own. Keep credentials and provider files out of Git.
2. Keep local network exceptions first. Insert the AI rules before broader Apple, Google and Meta rules. Keep your existing final rule. To use `General`, add it to your usual selector.
3. Choose your own service assignments. Check each group’s membership and order after loading. The filters use Mihomo’s backtick-separated priorities. A successful connectivity check does not guarantee that a service or account is available.

Surge’s `extended-matching` flag is omitted. Mihomo can match only the host information available to it. The example leaves DNS and sniffing settings unchanged. The Muse list includes `meta.com`, so other Meta traffic may also match.

## Auto-Update Pipeline

GitHub Actions (`.github/workflows/update-rules.yml`) runs daily (and supports manual `workflow_dispatch`), executes `scripts/build_rules.py` to pull upstream rules (`skk.moe`, `blackmatrix7`, `RocM301`), applies denylist filtering + deduplication + pinned baseline guarantees, and commits only when rule contents change.
