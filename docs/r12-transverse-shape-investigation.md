# Retained transverse mesh discrepancy

This diagnosis does not pass the failed spatial gate. `inspect_saved_shape.py`
reports nearest saved times, polyline length and maximum distance from the
endpoint chord; two analytic tests check straight/bowed geometry and rigid
transform invariance. These are separate from the 253-test full regression.

Near 0.2 s, maximum transverse displacement is 0.000405 mm for four cells,
0.00792 mm for eight cells, and **28.812 mm for sixteen cells**. At approximately
0.4 s the sixteen-cell value is 100.355 mm. The shape discrepancy is much larger
than an endpoint-only view suggests. Input report/frame hashes are retained in
`work/r25-transverse-shape-v1/summary.json`.

![Saved cable shapes](../work/r25-transverse-shape-v1/shape.png)

The plot was rendered and visually inspected. Y/Z residuals are relative to each
run's endpoint chord, not absolute world position. The left panel uses a log
scale with a 1e-12 m display floor. No between-frame extrema are inferred.

## Hypotheses, not conclusions

The growth occurs during payout/slack dynamics with zero bending rigidity and
zero aerodynamic drag. Longitudinal strain viscosity is not equivalent to
transverse regularization of a slack cable. It remains necessary to distinguish
time-integration error, spatial transport/discretization effects and instability
of the provisional physical model.

The abstract of [Shahruz's moving-string paper](https://arxiv.org/abs/0710.0872)
establishes a stability result below a critical axial speed for its specified
Kelvin-Voigt string model. This motivates investigating transport and transverse
motion, but its result has **not** been transferred to our changing-length,
free-end, tension-only cable. It is not evidence that this observed growth is
physical. A second author-hosted paper could not be fetched.

The independent sixteen-cell implicit run is still underway. Its comparison to
the matching explicit half-second state is the next discriminating check. Even
agreement would establish only agreement between time solvers on the same
spatial model, not correct continuum physics or mesh convergence.
