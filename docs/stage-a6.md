# Stage A6 — detailed attachment and target uncertainty

## Decision

**Development gate passed: 19/19 model checks, 36/36 focused tests and 486/486
tests in the complete repository regression.**

Stage A6 replaces the previous binary receiver-eligibility abstraction with a
bounded, parameterized candidate target/contact submodel. It distinguishes
geometric miss, speed-window miss, marginal retention, late-keeper rebound,
keeper pullout and provisional material-screen failure.

It is still simulation-only. No motion or support release is authorized, no
continuous runtime is advanced, and no structural or human-safety conclusion
is made.

The canonical result is
`simulation/results/stage_a6/candidate_detailed_attachment_uncertainty`.

## What was imported and what was redesigned

The nominal lateral/vertical contact offsets, projectile-axis misalignment and
incidence are copied field-exactly from the sealed A5B result. The A5B scenario,
model, summary and snapshot are hash checked, and the snapshot checksum is
recomputed before A6 runs.

The target itself is not bought hardware, so its throat is deliberately
redesigned as an editable candidate. The provisional spherical head radius is
`35 mm`; throat half-width and half-height are each `75 mm`. All target, keeper,
wall-layer, material and timing values are JSON inputs and can be replaced when
exact hardware or coupon data exists.

## Contact model and independent checks

The normal contact law uses a Hertz `F = k delta^(3/2)` elastic term plus a
penetration-scaled damping term. Target, liner, receiver frame, wall finish and
substrate proxy are reduced in series by adding their force-dependent
deflections. Component deflections reconstruct applied force to within
`1e-8 N`.

The zero-damping reference returns coefficient of restitution 1.0 and closes
energy to better than `1e-8` relative. The nominal damped case closes energy to
`8.29e-11` and impulse/momentum to `1.14e-15` relative. Halving the `2 us`
timestep changes peak force by `1.90e-10` and peak penetration by `1.23e-10`
relative.

The first implementation attempt failed its energy gate: clipping a negative
unloading force left `0.046 J` unaccounted. The law was corrected to use a
consistently penetration-scaled damping term; the acceptance threshold was not
relaxed.

## Nominal outcome

- classification: `CAPTURED_RETAINED`;
- peak contact force: `3612.31 N`;
- total series penetration: `17.185 mm`;
- contact duration: `4.864 ms`;
- coefficient of restitution before keeper retention: `0.8763`;
- modeled keeper close time: `2.500 ms`;
- keeper capacity after the provisional 10,000-cycle degradation rule:
  `3680 N`;
- development pull capacity factor: `1.519x` against the declared `1.4x`
  screen;
- operational 300 N proof deflection: `1.5 mm`.

The capacity and cycle rule are provisional design inputs. Passing these
screens is not a structural proof.

## Scenarios and uncertainty

Thirteen named cases exercise nominal and mirrored contact, a near-lip marginal
capture, lip/alignment/incidence misses, both speed-window edges, late keeper,
weak keeper, high energy, soft wall and stiff wall. They produce the intended
six distinct classifications without hidden capture promotion.

The full campaign includes:

- `2,835` deterministic offset/alignment/speed grid cases;
- `4,096` deterministic Halton samples across six uncertain inputs;
- `27` target stiffness, wall stiffness and damping combinations;
- seven detailed contact runs from 6–16 m/s to benchmark the reduced Hertz
  speed scaling.

The Halton box yields `25.61%` retained outcomes, `62.96%` geometric misses,
`8.72%` speed-window misses and `2.71%` late-keeper rebounds. These percentages
describe uniform coverage of a deliberately broad artificial box. They are
**not probabilities of success** because no real input distribution has been
measured.

## Verification record

The canonical campaign passes 19/19 acceptance gates. After binding the A5B
contact-history file as an additional exact dependency, the focused suite
passes 36/36 tests in `0.648 s`. On 2026-09-04, the complete historical
regression passed `486/486` tests in `1235.607 s`, with no skips or failures.

## Sources and their limited role

- NASA, *Contact Dynamics Predictions Utilizing a Soft-Sphere Discrete Element
  Method*: parameterized penetration/exponent/velocity/damping contact form.
- MIT OpenCourseWare, *Precision Machine Design — Contact Mechanics*: Hertz
  elastic contact reference.
- NIST, *Uncertainty in Finite Element Modeling and Failure Analysis*: why
  unmeasured material point estimates must not be treated as deterministic
  structural truth.
- NIST, *Metrologies for Non-linear Materials in Impact Mitigation*: need for
  dynamic material measurement and model updating.

The precise links are retained in the scenario and generated summary. These
sources support method selection, not the provisional coefficient values.

## Explicit remaining boundary

The wall-layer outputs are deflection and recoverable-energy utilization
proxies. There is no mesh-resolved stress, plasticity, fracture, delamination,
fastener load path, wear, roughness, contamination or temperature model. Keeper
cycling is a declared degradation sensitivity, not fatigue data. A6 also does
not replay flight through contact into retrieval; Stage 12A must do that without
a reset.

## Next checkpoint

Stage 11A can now consume both the Stage 10B cable-system checkpoint and the A6
attachment checkpoint to add environment, finite structure and external
contacts. Stage 11B then adds sensing/controller faults across that combined
boundary.
