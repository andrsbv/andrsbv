# Replaying the Metasploit documentation menu

[Browser replay](https://andrsbv.github.io/andrsbv/#navigation) · [PR 22458](https://github.com/rapid7/metasploit-framework/pull/22458) · [Recorded paths](paths.csv) · [Runner](check.py)

After opening Parent, close Child independently. Close Parent and open it again. The base leaves Child closed because it toggles each level independently. The patch passes the parent's new state down the chain.

## Results

Each run starts with Parent visible and its contents collapsed. The first three clicks agree on every path. On the fourth click, six paths leave Entry hidden when it should be visible. Both viewport widths produced the same traces.

| Revision | Four-click sequences per width | Mismatches at 390 px | Mismatches at 1280 px |
| --- | ---: | ---: | ---: |
| [Base](https://github.com/rapid7/metasploit-framework/blob/fb6c202977dfe9da1e2b07d2a3c6c8a5b2a0ac2b/docs/_includes/js/custom.js) | 217 | 6 | 6 |
| [Proposed change](https://github.com/andrsbv/metasploit-framework/commit/6745dd399442d13cf16cba0b16bec76dc1409860) | 217 | 0 | 0 |

## Reading the CSV

Five controls are in scope. P, C and G stand for Parent, Child and Grandchild. E and X expand and collapse all folders. The script enumerates every sequence of four activations that the expected menu permits, including repeated bulk actions. There are 3 possible first actions, 13 two-action prefixes, 53 three-action prefixes and 217 complete paths.

The reference tracks just the visible depth, independent of CSS classes. Opening a folder shows the whole single-child chain. Closing it hides every descendant. A depth of 0 means only Parent is visible. Depths 1, 2 and 3 add Child, Grandchild and Entry in order.

Each five-character field starts with the initial depth followed by one digit per click. Keep leading zeros when importing the CSV. For `PCPP` the base records `03101`. The expected and patched traces are both `03103`.

## Reproduce

Run from this directory with Python 3.11 or newer. The script checks each input against a pinned SHA-256 digest before loading it in the browser. Only the documentation JavaScript and CSS are needed.

```sh
work=$(mktemp -d)
python3 -m venv "$work/env"
py="$work/env/bin/python"
"$py" -m pip install playwright==1.55.0
"$py" -m playwright install chromium
base=https://raw.githubusercontent.com/rapid7/metasploit-framework/fb6c202977dfe9da1e2b07d2a3c6c8a5b2a0ac2b/docs
patch=https://raw.githubusercontent.com/andrsbv/metasploit-framework/6745dd399442d13cf16cba0b16bec76dc1409860/docs
curl -fsSL "$base/_includes/js/custom.js" -o "$work/base.js"
curl -fsSL "$patch/_includes/js/custom.js" -o "$work/patch.js"
curl -fsSL "$base/assets/css/main.css" -o "$work/main.css"
"$py" check.py "$work/base.js" "$work/patch.js" "$work/main.css" --check
```

Use `--chromium /path/to/chromium` to select a local browser. Omit `--check` to regenerate the data. The recorded runs used Python 3.12 and Chromium 140.0.7339.0 on Debian 13.

## Scope

The runner loads a reduced HTML page and the original stylesheet without its Jekyll header. It supplies the two theme event hooks, uses DOM click events and measures rendered visibility. Each run blocks network requests. No framework installation or Jekyll build is involved. These counts apply to this three-folder fixture. They do not estimate how often a visitor encounters the bug.
