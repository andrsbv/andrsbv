
"""Refresh portfolio URLs after rebuilding the local demos or preview figures."""

import argparse
import base64
from hashlib import sha256
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
LINKS = re.compile(r'(src|href)="((?:assets|demos|projects)/[^"?]+\.(?:svg|html))(?:\?v=[a-f0-9]+)?"')


def stamp(match):
    attribute, filename = match.groups()
    version = sha256((ROOT / filename).read_bytes()).hexdigest()[:10]
    return f'{attribute}="{filename}?v={version}"'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    page = ROOT / "index.html"
    original = page.read_text(encoding="utf-8")
    current = LINKS.sub(stamp, original)
    script, = re.findall(r"<script>(.*?)</script>", current, flags=re.S)
    digest = base64.b64encode(sha256(script.encode()).digest()).decode()
    current, n = re.subn(r"script-src 'sha256-[^']+'", f"script-src 'sha256-{digest}'", current)
    assert n == 1
    if parser.parse_args().check:
        if current != original:
            raise SystemExit("Run python scripts/update_links.py after rebuilding the demos.")
    elif original != current:
        page.write_text(current, encoding="utf-8")


if __name__ == "__main__":
    main()
