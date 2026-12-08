#!/usr/bin/env python3
"""Bump cache-bust query param on raw.githubusercontent.com image URLs in README.md.

GitHub proxies images through camo which caches aggressively. Adding a changing
?v= value makes camo fetch the fresh SVG after each profile refresh.

The value is derived from the target file's content hash, so the README only
changes when the image content actually changes (no noisy daily commits).
"""
import hashlib
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
URL_RE = re.compile(
    r'src="(https://raw\.githubusercontent\.com/OnoxIntel/Onoxintel/main/([^"?]+)(?:\?[^"]*)?)"'
)


def file_version(filename: str) -> str:
    path = ROOT / filename
    if not path.exists():
        return "missing"
    data = path.read_bytes()
    return hashlib.sha256(data).hexdigest()[:12]


def main():
    text = README.read_text(encoding="utf-8")

    def bust(m):
        filename = m.group(2)
        v = file_version(filename)
        url = f"https://raw.githubusercontent.com/OnoxIntel/Onoxintel/main/{filename}?v={v}"
        return f'src="{url}"'

    new = URL_RE.sub(bust, text)
    if new == text:
        print("no image URL changes")
        return 0
    README.write_text(new, encoding="utf-8", newline="\n")
    print("updated README image cache-bust tokens")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
