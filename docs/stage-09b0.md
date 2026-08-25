# Stage 9B-0 — strap and contact component benchmarks

## Decision

**Development gate passed: 17/17 checks, 19/19 focused tests and 324/324 full
repository tests.** The sealed Stage 9A pose/runtime is unchanged. This result approves four mathematical
component laws for use in a later static routed-harness model; it does not yet
approve the routed harness, body motion, hardware, human lifting or any
pressure/fit/safety conclusion.

The canonical result is
`simulation/results/stage_09b0/candidate_component_benchmarks`.

## Why this gate exists

Adding every strap, contact surface and adjuster at once would make failures
hard to diagnose. Stage 9B-0 therefore tests four small systems with known
answers:

1. a tension-only Kelvin-Voigt webbing element;
2. unilateral parallel branches with editable stiffness and slack;
3. a frictional wrap with the Euler-Eytelwein stick/slip bound;
4. uniform webbing contact around a circular compliant body proxy.

Only these component laws advance. The complete Stage 9A route network remains
Stage 9B-1 work.

## Inherited and provisional inputs

- Mean sealed Stage 9A line load: `807.602 N`.
- Provisional webbing reference length: `1.0 m`.
- Provisional width/thickness: `45 / 2 mm`.
- Provisional axial rigidity `EA`: `100 kN`.
- Provisional axial damping: `400 N s/m`.
- Parallel-branch reference length: `0.50 m`.
- Provisional circular contact radius/wrap: `160 mm / 120°`.
- Provisional foundation modulus: `20 MPa/m`.

These are Grade D software-development values. They must be replaced by a
selected harness/webbing, exact routing and coupon/contact data. The analytic
equations are validation references, not evidence for the provisional material
numbers.

## Webbing result

The axial stiffness is `EA/L = 100 kN/m`; the hand-calculated static extension
at the inherited load is `8.076 mm`. The implemented result matches exactly to
floating-point precision.

The dynamic element is driven through a 0.25 s smooth load ramp and integrated
for 3 s. It settles to the same extension:

| Quantity | Result |
|---|---:|
| Final extension error | `1.80e-16 m` |
| Final extension rate | `5.34e-15 m/s` |
| Peak tension | `823.14 N` |
| Maximum energy residual | `7.29e-11 J` |
| Half-step final difference | `3.47e-18 m` |

Compression and zero extension always produce zero strap force. A zero-load
dynamic case remains exactly at rest.

## Adjustment and load sharing

Two parallel `0.50 m` branches demonstrate why fit cannot be treated as visual
geometry only:

| Case | Left (N) | Right (N) | Meaning |
|---|---:|---:|---|
| equal branches | 403.80 | 403.80 | 50/50 |
| right 2 mm loose | 603.80 | 203.80 | approximately 75/25 |
| right 10 mm loose | 807.60 | 0 | loose branch inactive |
| right half stiffness | 538.40 | 269.20 | analytic 2/3–1/3 |

All cases close the total force within `2.28e-13 N`; no branch is allowed to
push. This is only a parallel toy network, but it proves that millimetre-scale
adjustment can materially alter modeled load share.

## Frictional wrap

For provisional `mu = 0.30` and `theta = 120°`:

- a `500 N` tail can support up to `937.23 N`, so the inherited demand sticks;
- a `250 N` tail supports only `468.61 N`, leaving `338.99 N` unsupported and
  producing a slip state;
- zero friction reduces the capacity exactly to the tail tension.

Sliding distance, heat, wear and stick-slip dynamics are not represented yet.

## Circular contact benchmark

The `256`-segment midpoint mesh converges to the analytic membrane resultant:

| Quantity | Result |
|---|---:|
| Finest resultant relative error | `2.79e-6` |
| Refinement ratios | approximately `4.00` |
| Arbitrary-rotation covariance error | `1.90e-12 N` |
| Descriptive uniform pressure | `112.17 kPa` |
| Foundation penetration | `5.61 mm` |
| Contact area | `0.01508 m²` |

The pressure is an output of the provisional circular/foundation model. There
is deliberately no injury, comfort, suitability or pass/fail threshold.

## Important topology finding

The Stage 9A connector was a virtual weighted point. It is **not** automatically
a physical ring joined directly to the upper and lower load nodes.

At each side, those two direct branch directions are essentially collinear. A
nonnegative two-tension equilibrium against the actual cable direction leaves:

- left residual: `59.693 N`, or `7.391%` of cable force;
- right residual: `59.693 N`, or `7.391%` of cable force.

Therefore a direct two-strap interpretation is rejected. Stage 9B-1 must select
and model a buildable topology using explicit routed wraps/contact, additional
load paths, or a different connector location. It may not force the old 55/45
split as if it emerged from physical equilibrium.

## Verification and invalid cases

The focused suite covers exact checkpoint lineage, no runtime advance,
provenance, unilateral behavior, analytic stiffness scaling, dynamic energy and
timestep convergence, zero-load rest, load-sharing stress grids, friction
boundaries, contact mesh/radius/rotation identities, direct-bridle feasible and
infeasible cases, invalid parameters, invalid mesh ordering, unknown sources,
forbidden pressure semantics, failed-gate sealing, canonical hashes and
checkpoint integrity.

The final full regression completed in `1619.873 s` with all `324` tests
passing. Both Stage 9A canonical integrity and every earlier 1D/2D/3D,
launch/capture, drivetrain, control and supported-motion reduction remained
green.

## Remaining Stage 9B work

Stage 9B-1 must:

1. choose an explicit provisional harness/connector topology;
2. convert Stage 9A polylines into finite webbing/contact elements;
3. add connector and body/clothing proxy surfaces;
4. solve static 3D equilibrium with tension-only constraints;
5. detect route tunneling, compression, slack, slip and unsupported residuals;
6. refine strap/contact discretization and sweep fit/adjustment/pose;
7. report pressure only descriptively;
8. rerun upstream dynamics whenever connector geometry changes.

Only after that static routed model passes may it be coupled to body motion.

## Reproduce

```powershell
python simulation/scripts/run_stage_09b0.py
python -m unittest simulation.tests.test_stage09b0_strap_contact_benchmarks -v
python -m unittest discover -s simulation/tests -v
```
