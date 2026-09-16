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
