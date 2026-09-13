# R24.a — motor preload from actual brake-held state

This experiment starts from the complete baseline checkpoint in
`work/r24-motion-handover-v2/case-0.json`, at 0.7776816795799067 s. It does not
construct a new equilibrium, zero velocities or reset the energy reference.
The physical state, event history and all previous commands are retained.

## Policy and prospective checks

1. Require a quiet body and reel, disconnected clutch, static brake and nearly
   unloaded motor. The present brake capacity is assumed to be 150 N m.
2. Evaluate the actual initial brake reaction (about -109.701 N m), not just
   person mass times gravity. This determines the target gearbox spring torque.
3. Engage the clutch while retaining the brake. Apply smooth quintic preload
   with the model-derived current/voltage feedforward and motor-speed damping.
4. After the ramp, require actual brake reaction magnitude below 1 N m, motor
   speed below 1 rad/s, body and material speeds below 0.005 m/s, current within
   1 A of the target, and both ports static. Require 10 ms sampled dwell.
5. Release the brake only after that guard. Observe another 20 ms with the
   motor/clutch supporting the load. If the guard never passes within the
   declared ramp-plus-30-ms horizon, retain the brake and report non-release.

The campaign uses a nominal 120 A command ceiling, half controller timestep,
and a deliberately insufficient 20 A command ceiling. The latter must **not**
release. The ceilings are simulation inputs, not purchased motor ratings.
Current is a dynamic state, not imposed equal to its command.

Frozen acceptance: exact initial physical-state identity; correct release or
non-release; accounted-energy error below 1e-6 J; phase current magnitude at
most 121 A, bus strictly 42–80 V and battery current -9–90 A (assumed envelope).
Released runs must retain motor-only support and quiet body/material motion for
20 ms. The half-step endpoint comparison uses 0.1 mm position, 5 mm/s speed
and 0.5 A current bounds. Event timing is sampled, not claimed identical.

Run `scripts/run_startup_preload.py --output work/NEW-startup-campaign` using
the pinned repository Python. Output refuses to overwrite evidence. The input
and physical/policy sources are hashed before running and checked afterward.

## Known limits and retained failures

The first unit-test assertion incorrectly expected zero initial voltage. A
quintic position ramp has nonzero initial jerk; the inductive current-rate
feedforward requires voltage at that instant. The controller was not changed;
the corrected independent analytical test and failed value are recorded in
`work/r24-startup-test-witness.md`.

This is exact-state control with instantaneous clutch/brake commands, no
actuator dynamics, no noisy sensors and no validated real component ratings.
The preload target is based on the initial load; this is not a general
disturbance-rejection controller. Only a short already-attached vertical case
is exercised. Supervisor timers are not yet restartable (R22.b). The previous
lift/stop prefix retains its historical controller source provenance; startup
is a new continuation of its current-policy physical endpoint, not a claim to
have rerun that prefix with the newly restartable motion controller.

The final source-manifest/plot cleanup is additionally covered by
`work/r22-r24-final-regression-v1/summary.json`: **448 tests pass**, unchanged
selected sources, no failures/errors/skips. This is the latest regression, not
an additional independent 448 physical scenarios. Startup physics/policy and its
campaign input hashes were unchanged by the cleanup.

## Results

`work/r24-startup-preload-v1/summary.json`: **all three cases and the declared
half-step endpoint comparison pass**, with unchanged input and policy/physical
sources. No initial physical state was reconstructed.

- Nominal release: 0.8377574717095085 s, 60.075792 ms after startup begins.
- Half-step release: 0.8377009031670136 s, 56.569 microseconds earlier.
- Both then complete the declared 20 ms motor-only observation.
- Baseline peak body speed over startup is 0.912707 mm/s; endpoint body speed
  is 0.234723 mm/s. This is quiet within the frozen bound, not perfectly static.
- Half-step endpoint differences: body height 1.2794e-8 m, body speed
  1.1991e-6 m/s, material speed 4.7310e-7 m/s and motor current 0.000553 A.
  Endpoints are aligned by time since release, not identical absolute clock.
- Maximum sampled energy error across the campaign: 6.5193e-9 J.
- Insufficient-current case: **no release**, static brake retained, final brake
  reaction -85.9454 N m. Actual current is dynamic and can transiently exceed
  the 20 A command clamp; the command clamp is not an ideal physical limiter.

`work/r24-startup-regression-v1/summary.json`: **447 tests pass**, no failures,
errors, skips or expected failures, unchanged selected sources. Six new startup
tests cover independent feedforward limits, guard channels, malformed inputs and
assessor fault injection. Synthetic assessor/stub tests are not physical cases.

Saved-state plot: `work/r24-startup-visual-v2/startup.png`, rendered and visually
inspected after moving the legend away from the weak-current trace. Original v1
is retained. All parent R gates remain open. In particular, startup from this
endpoint is not a fresh rerun of the whole updated lift/stop/startup lifecycle.
