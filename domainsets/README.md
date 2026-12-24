# Domestic domains for Surge

[direct.txt](direct.txt) is a byte-for-byte snapshot of the public [Loyalsoldier/surge-rules release](https://github.com/Loyalsoldier/surge-rules/blob/release/direct.txt). No device settings are needed to build it.

```ini
DOMAIN-SET,https://raw.githubusercontent.com/zonyos/surge-ai-rules/main/domainsets/direct.txt,DIRECT,update-interval=86400
```

Place the domain set after specific routing exceptions and before the final IP rules. A leading dot covers a domain and its subdomains. Check that the client has built an index before relying on the snapshot.

## Updates

The [workflow](../.github/workflows/update-direct.yml) runs daily at 00:17 UTC and supports manual runs on main. The job checks for HTTP 200, at least 90,000 distinct entries, changes within 10% of the previous count, valid domain syntax, required domestic matches and protected domains. It also checks additions and removals separately, rejects duplicate entries and blocks new top-level suffixes. The checks cover selected domains and cannot detect every possible routing mistake.

A failed check leaves the published file intact. Review upstream changes before accepting a new baseline. Use Git history to restore a known good snapshot. Pause the workflow first if a previously accepted upstream revision needs investigation.

Run offline tests from the repository root with `python3 -B -m unittest -v domainsets.test_direct`. To check upstream and update a working copy, run `python3 -B scripts/update_direct.py`.

## Attribution and license

The domain data is maintained by [Loyalsoldier and contributors](https://github.com/Loyalsoldier/surge-rules) under [GPL-3.0](LICENSE). See the [upstream build workflow](https://github.com/Loyalsoldier/surge-rules/blob/master/.github/workflows/run.yml), its [source list](https://github.com/Loyalsoldier/v2ray-rules-dat/blob/release/direct-list.txt) and [source acknowledgments](https://github.com/Loyalsoldier/v2ray-rules-dat). The original license text accompanies the snapshot. The mirror does not edit individual entries.
