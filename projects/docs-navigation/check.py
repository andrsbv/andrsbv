"""Replay four-click paths through the static documentation menu in Chromium."""
import argparse
import csv
from hashlib import sha256
import io
from pathlib import Path

from playwright.sync_api import sync_playwright

DIGESTS = {
    "base": "27645bbbbb03a2a690b4001ce55b625261d2afb1e1051f85ffcc80dfb84bf8b6",
    "patch": "0ef3eb50e7357abb12b8c6cd62cf2c654376244b938d64cd732202758d52e46a",
    "styles": "251e40760729483ecdfaf64a27b51397046d04a30a5ac4022077025998282430",
}
DATA = Path(__file__).with_name("paths.csv")
HTML = """<!doctype html>
<div class="module-list">
  <div class="module-controls">
    <a href="#" id="E" data-expand-all>Expand all</a>
    <a href="#" id="X" data-collapse-all>Collapse all</a>
  </div>
  <ul class="module-structure">
    <li class="folder">Home<ul>
      <li class="folder"><a href="#" id="P">Parent</a><ul>
        <li class="folder"><a href="#" id="C">Child</a><ul>
          <li class="folder"><a href="#" id="G">Grandchild</a><ul>
            <li><a href="#entry" id="L">Entry</a></li>
          </ul></li>
        </ul></li>
      </ul></li>
    </ul></li>
  </ul>
</div>
<script>
  window.jtd = {
    onReady: fn => fn(),
    addEvent: (node, type, fn) => node.addEventListener(type, fn)
  };
</script>"""


def read(path, key):
    content = path.read_text(encoding="utf-8")
    if sha256(content.encode()).hexdigest() != DIGESTS[key]:
        raise ValueError(f"Unexpected {key} source at {path}")
    return content


def paths(actions="", depths="0"):
    """Reference state equals the number of visible levels below Parent."""
    if len(actions) == 4:
        yield actions, depths
        return
    depth = int(depths[-1])
    for level, key in enumerate("PCG"):
        if level <= depth:
            # Closing a visible open folder hides its subtree. Opening a
            # closed folder reveals the whole chain, down to the entry.
            following = level if level < depth else 3
            yield from paths(actions + key, depths + str(following))
    yield from paths(actions + "E", depths + "3")
    yield from paths(actions + "X", depths + "0")


def replay(browser, width, css, script, sequences):
    page = browser.new_page(viewport={"width": width, "height": 800})
    page.route("**/*", lambda route: route.abort())
    page.set_content(HTML)
    page.add_style_tag(content=css)
    page.add_script_tag(content=script)
    # Observe rendered visibility, independent of the recursion and class names.
    actual = page.evaluate("""sequences => {
      const node = id => document.getElementById(id);
      const visible = id => node(id).getClientRects().length > 0;
      function depth() {
        const flags = Array.from("PCGL", visible);
        if (!flags[0] || flags.some((on,i) => i && on && !flags[i-1]))
          throw Error("noncontiguous menu");
        return String(flags.filter(Boolean).length - 1);
      }
      return sequences.map(path => {
        document.querySelectorAll(".module-structure ul").forEach(ul => ul.classList.remove("open"));
        let values = depth();
        for (const id of path) {
          if (!visible(id)) throw Error("action unavailable in " + path);
          node(id).click();
          values += depth();
        }
        return values;
      });
    }""", sequences)
    page.close()
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in DIGESTS:
        parser.add_argument(name, type=Path)
    parser.add_argument("--chromium", help="optional path to a local Chromium executable")
    parser.add_argument("--check", action="store_true", help="compare with the checked-in CSV")
    args = parser.parse_args()
    sources = {key: read(getattr(args, key), key) for key in DIGESTS}
    css = sources["styles"].split("---", 2)[-1]
    sequences, expected = zip(*paths())
    if len(set(sequences)) != 217 or len(sequences) != 217:
        raise ValueError("unexpected case count")
    observed = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium)
        print("Chromium", browser.version)
        for version in ("base", "patch"):
            for width in (390, 1280):
                actual = replay(browser, width, css, sources[version], sequences)
                if version in observed and actual != observed[version]:
                    raise ValueError("viewport-dependent results")
                observed[version] = actual
                failures = [s for s, a, e in zip(sequences, actual, expected, strict=True) if a != e]
                print(version, width, "mismatches", len(failures), *failures)
        browser.close()
    if tuple(observed["patch"]) != expected:
        raise ValueError("a patched path disagreed with the reference")
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(("path", "expected", "base", "patch"))
    writer.writerows(zip(sequences, expected, observed["base"], observed["patch"], strict=True))
    if args.check:
        if buf.getvalue() != DATA.read_text(encoding="ascii"):
            raise SystemExit("results differ from paths.csv")
    else:
        DATA.write_bytes(buf.getvalue().encode("ascii"))


if __name__ == "__main__":
    main()
