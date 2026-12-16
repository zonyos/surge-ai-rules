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

## Auto-Update Pipeline

GitHub Actions (`.github/workflows/update-rules.yml`) runs daily (and supports manual `workflow_dispatch`), executes `scripts/build_rules.py` to pull upstream rules (`skk.moe`, `blackmatrix7`, `RocM301`), applies denylist filtering + deduplication + pinned baseline guarantees, and commits only when rule contents change.
