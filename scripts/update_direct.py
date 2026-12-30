"""Refresh the public Surge DOMAIN-SET only after checking the whole download."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile

SOURCE = "https://raw.githubusercontent.com/Loyalsoldier/surge-rules/release/direct.txt"
TARGET = Path(__file__).resolve().parents[1] / "domainsets" / "direct.txt"
MINIMUM = 90_000
MAXIMUM_BYTES = 8 * 1024 * 1024
REQUIRED = ("servicewechat.com", "weixin.qq.com", "www.hunliji.com",
            "www.ddnsto.com", "www.kooldns.cn", "www.kooldns.com", "www.jd.com",
            "www.baidu.com")
PROTECTED = ("openai.com", "chatgpt.com", "anthropic.com", "claude.ai", "google.com",
             "github.com", "githubusercontent.com", "youtube.com", "cloudflare.com")
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")


def download(path):
    status = subprocess.check_output([
        "curl", "--disable", "--proto", "=https", "--silent", "--show-error",
        "--connect-timeout", "10", "--max-time", "60", "--retry", "2",
        "--max-filesize", str(MAXIMUM_BYTES), "--output", str(path),
        "--write-out", "%{http_code}", SOURCE
    ], text=True)
    if status != "200":
        raise ValueError("Expected HTTP 200")


def matches(entries, host):
    parts = host.split(".")
    return host in entries or any("." + ".".join(parts[i:]) in entries
                                  for i in range(len(parts)))


def deduplicate(data):
    lines = data.decode("ascii").removesuffix("\n").split("\n")
    seen = set()
    unique = []
    duplicates = []
    for line in lines:
        if line in seen:
            duplicates.append(line)
        else:
            seen.add(line)
            unique.append(line)
    return ("\n".join(unique) + "\n").encode("ascii"), duplicates


def validate(data, previous):
    if not data or len(data) > MAXIMUM_BYTES:
        raise ValueError("Invalid file size")
    lines = data.decode("ascii").removesuffix("\n").split("\n")
    entries = set(lines)
    if len(entries) < MINIMUM:
        raise ValueError("Too few unique domains")
    if len(lines) != len(entries):
        raise ValueError("Duplicate entries")
    if len(previous) < MINIMUM:
        raise ValueError("Missing or invalid baseline")
    if abs(len(entries) - len(previous)) * 10 > len(previous):
        raise ValueError("Count changed by more than 10%")
    if max(len(entries - previous), len(previous - entries)) * 10 > len(previous):
        raise ValueError("More than 10% added or removed")
    for row, entry in enumerate(lines, 1):
        host = entry.removeprefix(".")
        parts = host.split(".")
        if (len(host) > 253 or parts[-1].isdigit()
                or not all(LABEL.fullmatch(part) for part in parts)):
            raise ValueError(f"Invalid domain on line {row}")
        if len(parts) == 1 and entry not in previous:
            raise ValueError("New top-level rule requires review")
        if entry not in previous and any(host.endswith("." + root) for root in PROTECTED):
            raise ValueError("New entry under a protected domain")
    if not all(matches(entries, host) for host in REQUIRED):
        raise ValueError("Required domestic coverage missing")
    if any(matches(entries, host) for host in PROTECTED):
        raise ValueError("Protected domain matched")
    return len(entries)


def update(target=TARGET):
    old = target.read_bytes()
    previous = set(old.decode("ascii").splitlines())
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        candidate = Path(tmp) / "direct.txt"
        download(candidate)
        data = candidate.read_bytes()
        data, duplicates = deduplicate(data)
        if duplicates:
            print(f"Removed {len(duplicates)} duplicate entries: "
                  + ", ".join(duplicates[:10]))
            candidate.write_bytes(data)
        count = validate(data, previous)
        print(f"Validated {count} domains. SHA256 {hashlib.sha256(data).hexdigest()}")
        if target.read_bytes() != old:
            raise RuntimeError("Snapshot changed during download")
        if data != old:
            os.replace(candidate, target)
            return True
    return False


if __name__ == "__main__":
    print("Updated" if update() else "Unchanged")
