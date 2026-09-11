# Retained initial sparse stiff-wave failure

The initial `benchmark_implicit_flux.py` call failed with
`RuntimeError: Declared sparse flux RHS budget` at the 20,000-call limit.
No summary or passed result was produced. The traceback originated inside
SciPy Radau's collocation solve using the sparse finite-difference Jacobian.
The failure happened before the complete benchmark returned its case list.
Therefore the exact failing case is not asserted from the console evidence.
The initial three component tests passed, but did not cover this stiff case.

Next investigation: supply and independently finite-difference-check the exact
piecewise-smooth flux Jacobian. Preserve the budget and convergence limits.
