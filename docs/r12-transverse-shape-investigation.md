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

## Independent solver result: failure retained

The sixteen-cell implicit run completed 0.5 s in 2764.12 s wall time, with
5002 outer steps and maximum accounted-energy error 7.57e-9 J. Its strict
comparison against the matching explicit endpoint **fails**:

| Quantity | Difference | Existing limit |
|---|---:|---:|
| Generalized position | 0.0104557 | 1e-6 |
| Generalized rate | 0.379867 | 1e-5 |
| Circuit state | 4.093e-8 | 1e-5 |
| Heat/work ledgers | 0.002979 J | 1e-6 J |
| Captured anchor | 7.282e-5 m | 1e-6 m |
| Event time | 0.000271815 s | 1e-7 s |

Generalized coordinate metrics mix their declared coordinate units; they are not
all metres. Both solvers nevertheless show the large transverse shape: near
0.2 s the implicit value is 27.941 mm versus explicit 28.812 mm, and near 0.4 s
approximately 102.063 versus 100.355 mm (nearest saved times differ). This is
qualitative reproduction, **not** a passing solver comparison.

The strict result is retained in
`work/r25-implicit-capture500ms-mesh16-comparison-v3/cross-solver.json`.
The same-step implicit run with tolerance 1e-11 instead of 1e-9 completed in
3421.64 s, with maximum energy error 3.49e-10 J. Its strict tolerance comparison
also **fails**: q 8.560e-4, v 0.040012, ledger 2.219e-4 J, anchor 6.620e-6 m,
and event time 2.276e-5 s. Only the circuit difference meets its bound.
`work/r25-implicit-capture500ms-mesh16-tight-comparison-v3/tolerance.json`.
No existing threshold or physical coefficient was changed. More long runs at
ever tighter tolerance are not the next priority: the existing discretization
already has a retained transport-instability counterexample, and its large
mesh-dependent growth is not a qualified prediction. Work continues on the
first-order material-gradient/velocity transport and explicit boundary closure.

## Frozen tangent screen

An additional diagnostic differentiates the cable Y/Z acceleration sub-block
at saved states, with the remaining coordinates fixed for this local screen.
It includes mechanical/environment forces but omits applied electrical rotor
forces. It is **not** the full time-varying closed-loop stability operator.

At 0.05 s the largest real eigenvalues are approximately 73.65, 161.24 and
327.34 per second for 4, 8 and 16 cells. Halving the finite-difference increment
from 1e-6 to 5e-7 changes these values by less than 6e-9 per second at that time.
The mesh-dependent growth tendency is consistent with the observed problem;
it does not identify its physical or discretization cause. A known oscillator
and unstable-direction oracle tests the differentiation helper.

Next investigation must separate sensitivity of the existing discretization
from correct material transport. Adding damping until the plots agree would
not establish that distinction. Even successful time-solver agreement would
not establish correct continuum physics or mesh convergence.
