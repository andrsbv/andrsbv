"""Replay the AWS PR #300 Vite app with fresh, locally generated JWT fixtures."""

import argparse
import base64
from collections import Counter
from contextlib import contextmanager
import csv
import io
import json
from pathlib import Path
import subprocess
import time
from urllib.error import URLError
from urllib.request import build_opener, ProxyHandler

from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parent
SOURCE = "1d8d3cd528c8c27715d704fb334a8d655c14b38b"
ROUNDS = 5
ML_DSA = ("ML-DSA-44", "ML-DSA-65", "ML-DSA-87")
IMPORT = """async ([name, key]) => {
  try {
    await crypto.subtle.importKey('jwk', key, {name}, false, ['verify']);
    return true;
  } catch (e) {
    if (e instanceof DOMException && e.name === 'NotSupportedError') return false;
    throw e;
  }
}"""


def check_source(root):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root)

    if git("rev-parse", "HEAD").decode().strip() != SOURCE:
        raise ValueError(f"expected aws-jwt-verify {SOURCE}")
    diff = git("-c", "diff.suppressBlankEmpty=true", "diff", "--no-ext-diff", "--no-color",
               "--abbrev=7", "--diff-algorithm=myers", "--src-prefix=a/", "--dst-prefix=b/", "-U3", "HEAD")
    if diff != (HERE / "browser.patch").read_bytes():
        raise ValueError("expected only browser.patch applied to the working tree")
    installed = root / "tests/vite-app/node_modules/aws-jwt-verify/dist"
    files = list((root / "dist").rglob("*.js"))
    if not files or any(p.read_bytes() != (installed / p.relative_to(root / "dist")).read_bytes()
                        for p in files):
        raise ValueError("install the locally built package in tests/vite-app")


@contextmanager
def server(app, mode):
    port = "5173" if mode == "dev" else "4173"
    origin = f"http://127.0.0.1:{port}"
    cmd = ["node", "node_modules/vite/bin/vite.js"]
    if mode == "preview":
        cmd.append("preview")
    cmd += ["--host", "127.0.0.1", "--port", port, "--strictPort"]
    opener = build_opener(ProxyHandler({}))
    with subprocess.Popen(cmd, cwd=app, stdout=subprocess.DEVNULL) as process:
        try:
            for _ in range(100):
                if process.poll() is not None:
                    raise RuntimeError(f"Vite {mode} exited during startup")
                try:
                    with opener.open(origin, timeout=1) as response:
                        if response.status == 200:
                            break
                except URLError:
                    time.sleep(0.1)
            else:
                raise TimeoutError(f"Vite {mode} did not start")
            yield origin
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()


def fixtures(app):
    for task in ("tokengen", "build"):
        subprocess.run(["npm", "run", task], cwd=app, stdout=subprocess.DEVNULL, check=True)
    folder = app / "cypress/fixtures"
    data = json.loads((folder / "example-token-data.json").read_bytes())
    jwks = json.loads((folder / "example-JWKS.json").read_bytes())
    if data["JWKSURI"] != "/example-JWKS.json":
        raise ValueError("expected the local example JWKS")
    tokens = {"Ed25519": data["VALID_TOKEN_Ed25519"]}
    entries = data["VALID_TOKENS_ML_DSA"]
    if sorted(x["alg"] for x in entries) != list(ML_DSA):
        raise ValueError("expected each ML-DSA fixture exactly once")
    tokens.update({x["alg"]: x["token"] for x in entries})
    return data, jwks, tokens


def verify(page, origin, data, jwks, alg, token):
    header = json.loads(base64.urlsafe_b64decode(token.split(".")[0] + "=="))
    key, = [k for k in jwks["keys"] if k["kid"] == header["kid"]]
    expected = "EdDSA" if alg == "Ed25519" else alg
    if key["alg"] != expected or header["alg"] != expected:
        raise ValueError("fixture algorithm mismatch")
    if alg in ML_DSA and key["kty"] != "AKP":
        raise ValueError("expected an AKP public key")
    if not page.evaluate(IMPORT, [alg, key]):
        if alg == "Ed25519":
            raise RuntimeError("Ed25519 control unavailable")
        return "unsupported"
    for name in ("issuer", "audience", "jwksuri"):
        page.locator("#" + name).fill(data[name.upper()])
    page.locator("#jwt").fill(token)
    page.locator("#jwt").press("End")
    expect(page.locator("#result")).to_have_text("Unverified")
    with page.expect_response(origin + data["JWKSURI"]) as event:
        page.locator("#verifyrsa").click()
    if event.value.json() != jwks:
        raise RuntimeError("app served a stale key set")
    expect(page.locator("#result")).to_have_text("Verified")
    payload = json.loads(page.locator("#prettyprint").inner_text())
    claims = {"sub": "TEST DATA", "iss": data["ISSUER"], "aud": data["AUDIENCE"], "hēłłœ": "wørłd"}
    if any(payload.get(k) != v for k, v in claims.items()):
        raise ValueError(f"unexpected verified payload for {alg}")
    return "verified"


def measure(app, browsers):
    counts = Counter()
    seen = set()
    for i in range(ROUNDS):
        data, jwks, tokens = fixtures(app)
        keys = {k["pub"] for k in jwks["keys"] if k["kty"] == "AKP"}
        if len(keys) != len(ML_DSA) or seen.intersection(keys):
            raise ValueError("expected fresh ML-DSA public keys")
        seen.update(keys)
        for mode in ("dev", "preview"):
            with server(app, mode) as origin:
                for browser in browsers:
                    page = browser.new_page(service_workers="block")
                    try:
                        page.route("**/*", lambda route: route.continue_()
                                   if route.request.url.startswith(origin + "/") else route.abort())
                        page.goto(origin)
                        for alg, token in tokens.items():
                            result = verify(page, origin, data, jwks, alg, token)
                            counts[browser.version, mode, alg, result] += 1
                    finally:
                        page.close()
        print(f"Completed fixture set {i + 1}/{ROUNDS}", flush=True)
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["chromium", "mode", "algorithm", "trials", "verified", "unsupported"])
    for version, mode, alg in sorted({k[:3] for k in counts}):
        yes, pending = (counts[version, mode, alg, k] for k in ("verified", "unsupported"))
        if yes + pending != ROUNDS:
            raise RuntimeError("incomplete observations")
        writer.writerow([version, mode, alg, ROUNDS, yes, pending])
    return out.getvalue().encode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("chromium", type=Path, nargs=2)
    parser.add_argument("--write", action="store_true", help="record a new complete run")
    args = parser.parse_args()
    root = args.checkout.resolve()
    check_source(root)
    with sync_playwright() as p:
        browsers = [p.chromium.launch(executable_path=str(path.resolve())) for path in args.chromium]
        if browsers[0].version == browsers[1].version:
            raise ValueError("supply two different Chromium builds")
        result = measure(root / "tests/vite-app", browsers)
    check_source(root)
    target = HERE / "results.csv"
    if args.write:
        target.write_bytes(result)
    if target.read_bytes() != result:
        raise SystemExit("measurements differ from results.csv")
    print(result.decode("ascii"), end="")


if __name__ == "__main__":
    main()
