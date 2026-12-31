# Can a browser verify an ML-DSA JWT?

The Vite app in [aws-jwt-verify PR #300](https://github.com/awslabs/aws-jwt-verify/pull/300) verified all **30 ML-DSA tokens** in Chromium 158. Chromium 143 reported `NotSupportedError` while importing the public key for every ML-DSA case. Ed25519 worked in both builds.

[Run a local Web Crypto check](https://andrsbv.github.io/andrsbv/#jwt-browser) · [All 16 results](results.csv) · [Test patch](browser.patch) · [Playwright replay](replay.py)

| Algorithm | Chromium 143.0.7499.0 | Chromium 158.0.8127.0 |
| --- | --- | --- |
| Ed25519 | 10/10 verified | 10/10 verified |
| ML-DSA-44 | 10 unsupported | 10/10 verified |
| ML-DSA-65 | 10 unsupported | 10/10 verified |
| ML-DSA-87 | 10 unsupported | 10/10 verified |

## What ran

[Issue #304](https://github.com/awslabs/aws-jwt-verify/issues/304) asks how to include browser coverage while support varies. I tested [the proposed implementation at 1d8d3cd](https://github.com/awslabs/aws-jwt-verify/tree/1d8d3cd528c8c27715d704fb334a8d655c14b38b). The patch changes three test files. The verifier and Vite application are unchanged.

1. Node 24 generates five independent fixture sets. Each set contains one valid token per algorithm. The same four tokens go through both Vite modes and both browsers. That gives 20 distinct tokens and 80 observations.
2. The replay matches the token to its public key by key ID. It checks the declared algorithm and ML-DSA key type, then asks Web Crypto to import the key. Only a `NotSupportedError` during import counts as unsupported. All other import errors stop the run.
3. When import succeeds, Playwright submits the local form, checks that the app fetched the expected JWKS, waits for a verified result and checks the issuer, audience, subject and a Unicode claim. Ed25519 must pass in every configuration. Browser requests outside the local Vite origin are blocked.
4. The patch adds three analogous Cypress cases with a runtime guard. TypeScript, ESLint and the project's Webpack configuration passed. I ran the app with Playwright. The Cypress binary download was unavailable, so the Cypress cases themselves and the upstream Firefox job remain untested.

I repeated the comparison with fresh keys and got the same CSV. The counts apply to these two Linux headless builds with their default algorithm settings. They cannot establish support in a different browser or a released AWS package. The live check in the portfolio separately exercises the viewer's Web Crypto API with a short message and a fresh in-memory key pair per algorithm.

All 241 functional tests passed in a clean checkout. I kept the 16 timing checks separate from the replay. With the project's CI thresholds, one full run passed 257/257 tests. A repeat passed 256/257, with cached ES512 above its time budget. With the stricter local thresholds, eight timing tests exceeded their budgets on the patch and five on unmodified PR #300. These runs do not establish a performance difference.

## Reproduce

Use a disposable checkout. Fixture generation overwrites local test data. I used Linux x86-64, Python 3.12, Playwright 1.62.0, Node 24.24.0 and npm 11.21.3. Start in this directory with a Python virtual environment active. The Vite servers require free loopback ports 5173 and 4173.

```sh
python -m pip install playwright==1.62.0
study=$PWD
work=$(mktemp -d)
git init -q "$work/aws"
git -C "$work/aws" fetch -q --depth 1 https://github.com/awslabs/aws-jwt-verify.git 1d8d3cd528c8c27715d704fb334a8d655c14b38b
git -C "$work/aws" checkout -q --detach FETCH_HEAD
git -C "$work/aws" apply "$study/browser.patch"
(
  set -e
  cd "$work/aws"
  npm ci --ignore-scripts --no-audit --no-fund
  npm run pack-for-tests
  ./node_modules/.bin/jest --runInBand tests/unit --testNamePattern='^(?!speed tests jwt)'
  cd tests/vite-app
  npm ci --ignore-scripts --no-audit --no-fund
  npm install --ignore-scripts --no-save --no-package-lock --no-audit ../../aws-jwt-verify.tgz
  npm run tokengen
  ./node_modules/.bin/tsc --noEmit -p cypress
)
```

To include all timing checks separately, run `(cd "$work/aws" && CI=true ./node_modules/.bin/jest --runInBand tests/unit)`.

I used the two Linux headless executables from [@sparticuz/chromium](https://github.com/Sparticuz/chromium). To extract the same builds on a system with the Chromium runtime libraries installed, run the following in the same shell.

```sh
(
  set -eu
  cd "$work"
  for version in 143.0.4 158.0.1
  do
    archive=$(npm pack --silent --ignore-scripts "@sparticuz/chromium@$version")
    tar -xOf "$archive" package/bin/chromium.br |
      node -e 'process.stdin.pipe(require("node:zlib").createBrotliDecompress()).pipe(process.stdout)' > "chromium-${version%%.*}"
  done
  sha256sum -c <<'CHECKSUMS'
52bfc7e573cc3d0f1647ef4c10e646c47ae7bf5f9a7e8c0f7832abd961fb5c0c  chromium-143
78af8b346e62fd075f14f898754c867a217302095cac0efb5560f9307aff3121  chromium-158
CHECKSUMS
  chmod +x chromium-143 chromium-158
)
python replay.py "$work/aws" "$work/chromium-143" "$work/chromium-158"
```

The script checks the revision, the test diff and the installed package against the local build. It compares the completed run byte for byte with [results.csv](results.csv). Use `--write` only when deliberately recording new measurements. The published files contain no generated tokens or keys.

The patch applies to [aws-jwt-verify](https://github.com/awslabs/aws-jwt-verify) under the [Apache License 2.0](https://github.com/awslabs/aws-jwt-verify/blob/1d8d3cd528c8c27715d704fb334a8d655c14b38b/LICENSE). Upstream notice follows.

> Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
