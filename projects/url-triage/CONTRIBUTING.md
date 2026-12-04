# Contributing

Useful first contributions include minimal parser edge cases, false-positive examples, documentation fixes and a Spanish display mode.

1. Add a synthetic URL using `example.com`, `example.org`, `.example` or documentation IP ranges. Never submit live incident URLs, tokens, credentials or employer data.
2. Explain the expected behavior. Pair new signals with a benign counterexample.
3. Run `python -m unittest discover -s tests -v` on Python 3.11+.
4. Keep analysis offline. No link visiting, telemetry, executable content or hidden reputation calls.
5. Describe the impact on output schema and scores in your pull request.

Scores must remain explainable and must never be presented as a probability, confirmed phishing or guaranteed safety. Be respectful and credit other contributors. Contributions use the repository's MIT license.

