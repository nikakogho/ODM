# Stage 10A — distributed flexible-cable benchmarks

## Decision

**Development gate passed: 18/18 model checks, 29/29 focused tests and 415/415
tests in the complete repository regression.**

Stage 10A implements a parameterized tension-only distributed cable kernel and
validates it independently. It has not been substituted into the moving Stage
9B-3 body/winch model. Hardware prediction, support release and human use remain
prohibited.

The canonical result is
`simulation/results/stage_10a/candidate_distributed_flexible_cable_benchmarks`.

## What is now represented

- Cable mass is distributed to nodes from the declared linear density.
- Axial segment forces use explicit rest lengths, `EA`, strain and relative
  axial speed; compression is exactly zero.
- Every segment applies equal-and-opposite endpoint forces, so internal force
  and moment ledgers close in 3D.
- An optional small bending operator is present and separately benchmarked. Its
  present rigidity is a provisional input, not a measured rope property.

All cable properties remain editable JSON inputs. The current `EA = 2.5 MN`,
linear density `0.015 kg/m` and bending rigidity `0.02 N m²` are explicitly
provisional.

## Independent reductions

### Axial wave

Uniform lumped masses and springs are compared with the fixed-end continuum
wave equation over 16, 32, 64 and 128 segments. The 128-segment fundamental
frequency error is `2.510e-5` relative. A velocity-Verlet time simulation
matches the discrete modal period within `6.42e-7` relative and limits maximum
energy drift to `3.85e-6`; halving the timestep changes the measured period by
`1.87e-9 s` and reduces energy drift.

The provisional inputs imply an axial wave speed of `12,909.94 m/s` and a
one-way 25 m travel time of `1.9365 ms`. These are model outputs awaiting cable
coupon data, not measured claims.

### Static catenary

A discrete extensible equilibrium is solved by horizontal-tension bisection and
compared with the closed-form inextensible catenary. For a `10.0 m` span and
`10.05 m` rest length, the analytic sag is `0.433770 m`; the 128-segment result
is `0.433858 m`, a `2.027e-4` relative difference. Internal node-force and
endpoint-height residuals remain below `8e-17` in SI units. Increasing rest
length increases sag and decreases horizontal tension as required.

### Elastic pendulum

A two-degree-of-freedom elastic pendulum is integrated with fourth-order
Runge–Kutta. Its measured `2.838955 s` period differs from the small-angle
`2.837491 s` reference by `5.158e-4` relative. Correct total mechanical energy
drifts by less than `8e-14`; halving the timestep changes the measured period
only at floating-point roundoff.

### Tension and bending

The centered discrete tension-plus-Euler–Bernoulli operator converges to the
continuum modal frequency. The finest relative error is `2.510e-5` at `800 N`.
A separate zero-tension pure-bending reduction has `5.020e-5` finest error.
At `800 N`, the provisional bending term supplies only `2.467e-6` of modal
stiffness, so later moving simulations must not exaggerate it.

## 3D invariants and adversarial checks

- internal force residual: `2.27e-13 N`;
- internal moment residual: `1.88e-12 N m`;
- rotation covariance error: `1.46e-11 N`;
- large-translation invariance error: `4.43e-9 N`;
- one-segment `EA/L` reduction error: `2.18e-11 N`;
- exact zero compression under geometric slack or compressive damping;
- exact mass preservation under nonuniform segment lengths;
- rejected zero-length segments, invalid meshes, nonfinite/negative properties,
  impossible catenaries and empty configurations;
- stale/tampered dependency and checkpoint detection;
- JSON-only parameter changes without source edits;
- four `EA`/density sensitivities with the required square-root wave-speed
  directions.

## Verification record

The canonical campaign passes all `18/18` acceptance gates. The focused suite
passes `29/29` tests in `1.717 s`. On 2026-08-25, the complete historical
regression passed `415/415` tests in `1272.991 s` with no skipped or failed test.

## Sources used for benchmark equations

- MIT OpenCourseWare, *The 1-D Wave Equation*:
  `https://ocw.mit.edu/courses/18-303-linear-partial-differential-equations-fall-2006/22ead9d70b36836a68d13c7393e19649_waveeqni.pdf`
- MIT OpenCourseWare, *Mooring Dynamics — Static Analysis: Catenary Cable*:
  `https://www.ocw.mit.edu/courses/2-019-design-of-ocean-systems-spring-2011/0d0caa7a8c2fb697e4507b2be378a925_MIT2_019S11_MD2.pdf`
- U.S. DOT/FHWA, theoretical versus finite-element taut-string and
  Euler–Bernoulli beam frequencies:
  `https://www.govinfo.gov/content/pkg/GOVPUB-TD2-PURL-gpo54097/pdf/GOVPUB-TD2-PURL-gpo54097.pdf`

## What remains absent

- guide, termination, capstan and storage-drum contact;
- measured braid hysteresis, creep and rate/temperature dependence;
- body, wall, obstacle and severed-line contact;
- substitution into the moving Stage 9B-3 boundary.

## Next checkpoint

Stage 10B adds guides, termination compliance, capstan traction and helical
storage, benchmarks detailed versus reduced laws, and only then reintegrates an
accepted reduced flexible-cable boundary with the supported motion model.

