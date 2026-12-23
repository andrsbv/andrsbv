# Andrés Bohórquez

I build **scientific software in Python** and **Linux systems in C++**. I study computer science at ESPOL in Guayaquil, Ecuador. I’ve worked in operational risk at Banco Guayaquil and software engineering at Solinal.

[**Interactive portfolio**](https://andrsbv.github.io/andrsbv/) · [Experience](https://andrsbv.github.io/#experience) · [LinkedIn](https://www.linkedin.com/in/andr3sbv/) · [Email](mailto:andres.bohorquez.villao23@gmail.com)

## Selected work

| Project | What you can test | Demo |
| --- | --- | --- |
| [Six-State Boundary](https://github.com/andrsbv/six-state-boundary) | Two optical channels have the same mean error. Move error between axes to see when their predictions diverge. | [Optical bench](https://andrsbv.github.io/six-state-boundary/?avg=28&shift=edge) |
| [Boundary HTTP](https://github.com/andrsbv/boundary-http) | C++20, epoll and bounded workers. Compare two runs with similar deadline miss rates and very different streaks. | [Latency traces](https://andrsbv.github.io/andrsbv/demos/boundary-latency.html?pair=3&us=10000#order) |
| [Workflow Trust Auditor](https://github.com/andrsbv/workflow-trust-auditor) | Trace an input across four GitHub Actions files and verify the fix offline. | [Review the diff](https://andrsbv.github.io/andrsbv/demos/workflow-trust-casebook/#render/split) |

## Numerical and systems experiments

[![Three measurements from the D3, SciPy and HTTP studies. Histogram mismatches in 149 of 325 configurations, an odds ratio that should stay at four and deadline streaks of 14 and 7.](assets/measurements.svg)](https://andrsbv.github.io/andrsbv/#contributions)

**D3** · I [verified Fil’s histogram fix](https://github.com/d3/d3-array/pull/296#issuecomment-7979121829) against Python’s binary search. In a follow-up with 36,166 inputs, the base misplaced 2,527 points with fixed limits and 2,810 when D3 chose the limits. The proposed fix matched both reference runs. [Try three numbers](https://andrsbv.github.io/andrsbv/#domains) · [Reproduce the comparison](projects/numerical-checks#when-the-maximum-becomes-a-cut).

**SciPy** · Increasing a table’s scale by one can turn an odds ratio of 4 into nearly −4. My local patch passed all 107 tests in the affected module. [Find the first overflow](https://andrsbv.github.io/andrsbv/#ratios) · [Check the source and data](projects/numerical-checks#scipy-sample-odds-ratios).

[More projects](https://andrsbv.github.io/#projects) · [Automated checks](https://github.com/andrsbv/andrsbv/actions/workflows/security-projects.yml) · [Report an issue](https://github.com/andrsbv/andrsbv/issues)
