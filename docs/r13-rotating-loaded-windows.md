# Rotating loaded windows — 16 September 2026

## What is being tested

The 1 ms full-stiffness campaign completed numerically but **failed** its
minimum-rise requirement. That receipt is unchanged. The next experiments
extend the physical observation window; they do not soften the cable, increase
the motor rating, erase accumulated heat, or loosen the old numerical criteria.

- 10 ms: hold and increased retrieval voltage; 8/16 cells; Radau at two
  maximum steps plus independent RK45; two contiguous 5 ms intervals.
- 100 ms: hold and increased retrieval voltage; 8/16 cells and half maximum
  step; ten contiguous 10 ms intervals. This uses one held duty, not the old
  sampled position controller. Its minimum extra-rise gate is 10 micrometres.

The assumed clutch capacity is 150 Nm, not the previous nonlimiting 1000 Nm.
This is a test parameter, **not a selected or qualified physical clutch**.
The dry load is 160 kg: 120 kg person plus 40 kg carried mass. The carrier can
rotate, but still has a lumped body, outlet at its origin, an ideal internal
guide and an ideal fixed anchor. These experiments cannot qualify a harness,
attachment to an arbitrary wall, complete travel, or thermal endurance.

The runners record a prospective manifest before evaluation, refuse existing
output directories, retain failed gates/exceptions, and check source hashes.
Each interval preserves physical state and nine heat ledgers. Signed numerical
defect is summed against one original energy reference, never used as a force.
The two campaigns can run concurrently, so wall times are diagnostic, not a
controlled speed benchmark.

## Solver-cost and coordinate checks

The locked solver now distinguishes accepted steps, function/Jacobian/LU
counts, integration evaluations and independent heat-quadrature evaluations.
A dedicated test checks accounting for explicit and implicit solvers. This
instrumentation does not change the equations or accepted state.

The initial 16-cell hold interval at 10 ms campaign settings used 406 accepted
steps, only two Jacobian evaluations, and 3,248 additional quadrature calls.
Thus repeatedly optimizing Jacobian construction alone would miss a large
part of the observed cost. Changing the maximum step from 1 ms to 0.5 ms
produced identical hold results: the adaptive solver was already taking
smaller steps. The independent RK45 comparison is therefore important.

A separate world-coordinate covariance test covers 16 combinations of scalar
or directional flux, free or anchored hook, taut or slack material, and signed
material flow, with offset outlets/drum centers and nonzero gravity. A common
world rotation must rotate physical accelerations, momentum, angular momentum
and anchor reactions, without changing current, heat, energy or friction mode.
All combinations passed. The first test-fixture attempt supplied NumPy scalar
gravity values to an existing strict plain-number input contract; converting
those fixture values to Python floats corrected the input, not the physics.

## Results

The **10 ms campaign passes all nine gates and nine focused tests**, with
unchanged sources. Its maximum whole-state Radau/RK45 difference is 4.25e-11;
the 8/16-cell body-state comparison is 5.12e-5 in the declared mixed-coordinate
norm. The fine powered height is 3.7634e-7 m (0.376 micrometres), versus
2.2611e-10 m for hold. Current reaches approximately -66.47 A at the powered
endpoint. This is observable initial motion, not useful full travel.

The **100 ms campaign completed but failed its spatial gate**. Powered rise
relative to hold is 0.587814 mm; energy, closure, current, clutch capacity and
movement gates pass. The 8/16-cell maximum mixed-coordinate difference over
the saved times is 5.1191e-4, above the declared 1e-4 limit. The final height
difference is only 4.65e-8 m, so this is not evidence of failed lifting. At the
endpoint the largest difference is motor angular speed, 9.40e-5 rad/s; the
trajectory-wide peak must be identified before choosing the next remedy.
The two maximum-step settings produce identical trajectories, so this is
not an effective temporal refinement for this adaptive run. It must not be
advertised as strong independent temporal evidence at 100 ms.

Next: report errors in physical units, test a finer spatial mesh, and make
the temporal refinement actually affect accepted steps. Preserve this failed
prospective gate rather than reinterpret it as a pass:

- `work/r13-rotating-loaded-window-v1/`
- `work/r13-rotating-loaded-travel-v1/`

The prior 559-test anchored regression predates the new solver statistics and
two new test modules. It must not be presented as their regression receipt.

## Effective refinement attempt and runtime failure

`work/r13-loaded-refinement-v1` attempted 32 cells at the original tolerance
and 16 cells at tenfold tighter tolerance. It exhausted the existing interval
budget in the first 32-cell case; no finer result is accepted. The previously
failed mixed-unit gate is retained.

The dimensional diagnostic identifies the maximum at 80 ms in motor speed:
5.1191e-4 rad/s. Other whole-trajectory maxima are 4.65e-8 m body position,
2.35e-6 m/s body velocity and 1.88e-4 A current. The new prospective diagnostic
budgets separate these units and require the dominant mesh error to decrease.
The 1e-3 rad/s motor budget corresponds to approximately 2.8e-6 m/s at the
drum through 25:1 gearing; the angle budget likewise corresponds to a fraction
of a micrometre. These are numerical diagnostic budgets, not safety margins.

`work/r13-offset-loaded-window-v1` completed three implicit off-center
10 ms cases but exhausted the budget in the independent explicit comparison.
The fine implicit trajectory rotates about two axes (approximately -0.000232
and 0.000772 rad), and drops about 8.82 micrometres as the unrestrained outlet
torque rotates the carrier. No harness-restraint torque is invented. The
overall off-center campaign remains incomplete, not a pass.

The single-thread full retry (`work/r13-offset-loaded-window-v2`) also reached
the runtime limit during explicit heat quadrature. A separate continuation
uses four contiguous 2.5 ms RK45 intervals rather than two 5 ms intervals,
preserving the physical state, heat and original energy at each boundary.
It passes all four independent-comparison gates with maximum full-state
difference **5.47e-11** versus the saved Radau endpoint. Each interval retains
the same 120-second cap; no simulation state is reset. Its 8/16-cell dimensional
diagnostic passes, but the original mixed-coordinate spatial criterion still
fails (3.86e-4 versus 1e-4) and is not relabeled. See
`work/r13-offset-explicit-continuation-v1` for the complete receipt.

A process-local BLAS-thread microbenchmark preserves solutions to 5.21e-18,
but its timings occurred under concurrent load and do not qualify the full
solver. A separate full-equation fresh-process policy comparison is required
before adopting that runtime setting. No global environment is changed.

That follow-up (`work/r12-loaded-blas-policy-v1`) now **passes**: 16/32-cell
full-equation 1 ms state differences are 4.25e-13 and 2.31e-13. Measured
integration-time ratios are 2.05 and 3.06. This supports an explicitly recorded
process-local `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1` retry; it does not
establish these ratios for every problem size or machine.

The retry `work/r13-loaded-refinement-v2` **passes all nine gates and two
metric tests**, unchanged sources. The 16/32-cell body-position difference is
2.325e-8 m; motor-rate difference 2.5613e-4 rad/s, approximately half the prior
8/16-cell error. Current differs by at most 9.39e-5 A. Tenfold tighter temporal
tolerance increases accepted steps from 1,843 to 3,091, with maximum body
position change 1.23e-16 m and current change 2.73e-12 A at saved times.
The numerical error is therefore predominantly spatial in this fixture and
meets the new dimensional diagnostic budgets. The old mixed-coordinate gate
is still not passed or overwritten. This supports only the bounded 100 ms
centered open-loop motion, not a complete controlled lift, harness or system.

An exact-state continuous tracking policy has also been prepared separately
for the centered model: three tests cover actual hold-duty recovery, current
and voltage clamps, stop-reference geometry, and invalid layouts/states.
It is **not yet integrated into a motion trajectory**. Its spring/damper
approximation is only controller design; it cannot replace the nonlinear cable
force law. The current command clamp is 100 A, not the older 120 A assumption.

## Reading the saved behavior

![Centered rise and off-center attachment torque](../work/r13-loaded-attachment-visual-v2/loaded-attachment-comparison.png)

The top plots cover 100 ms and show less than a millimetre of centered rise.
The lower plots cover only 10 ms: moving the force application point creates
a lever arm and rotates the lumped carrier. Those clocks and scales are
different deliberately and labeled. The schematic uses initial geometry;
it is not a drawing of an approved harness. The image was visually checked;
the first render had overlapping titles and was replaced by the v2 layout.
