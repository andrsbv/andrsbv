# What do the JWS creator tests actually check?

[Run the comparison in the portfolio](https://andrsbv.github.io/andrsbv/#jws) · [Apple PR 229](https://github.com/apple/app-store-server-library-python/pull/229) · [Per-test results](results.csv)

The original suite passes all 14 tests. So does the proposed suite. To tell the two apart, run each on exactly the same local signing code, changing one input to the encoder at a time.

Seven tests reach the encoder. Here is how many of those seven detected each deliberate change.

| Input to PyJWT | Original tests | Proposed tests |
| --- | ---: | ---: |
| Unchanged | 0 | 0 |
| Another P-256 signing key | 2 | 7 |
| Another audience, signed by the expected key | 5 | 7 |

Five original cases read claims without verifying the signature. Three of those still assert the audience. The two promotional-offer cases with an omitted or missing transaction ID checked neither property. In the proposed tests, all seven use the public key from the test fixture, the ES256 algorithm and their own expected audience.

These numbers measure test sensitivity. The library under test stays at version 4.0.0 throughout. No tokens go to Apple. The experiment makes no claim about how a production service accepts requests.

## Repeat locally

Use Python 3.12 and Git. Run from this directory. The two snapshots differ only in the test module used here. The script checks the hashes of that module, the shared helper and the public test fixture before loading them into a temporary directory.

```sh
work=$(mktemp -d)
python3.12 -m venv "$work/env"
. "$work/env/bin/activate"
python -m pip install app-store-server-library==4.0.0 PyJWT==2.13.0 cryptography==50.0.0
git clone --no-checkout https://github.com/andrsbv/app-store-server-library-python.git "$work/apple"
git -C "$work/apple" worktree add --detach "$work/original" 510cb02d0016fde315b1daa94ef2adde2af38881
git -C "$work/apple" worktree add --detach "$work/proposed" 38b27da96a8089df71536762d20bb19ba7b39190
python replay.py "$work/original" "$work/proposed" > "$work/results.csv"
diff -u results.csv "$work/results.csv"
```

[The runner](replay.py) calls the unmodified encoder in all conditions. A temporary wrapper either forwards the inputs unchanged, substitutes a fresh local key, or replaces the audience with a test string. Each run checks that 14 tests finish, seven reach the encoder, and the other seven pass. The CSV reports only the signing cases and distinguishes an explicit assertion from a PyJWT verification error. The original and proposed tests were compared four times with fresh keys and identical outcomes.

[Original tests](https://github.com/apple/app-store-server-library-python/blob/510cb02d0016fde315b1daa94ef2adde2af38881/tests/test_jws_signature_creator.py) · [Proposed tests](https://github.com/andrsbv/app-store-server-library-python/blob/38b27da96a8089df71536762d20bb19ba7b39190/tests/test_jws_signature_creator.py)
