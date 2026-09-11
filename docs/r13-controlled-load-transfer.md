# Motor-to-brake transfer: controlled unloading reference

This is an R06/R08/R13 enabling checkpoint, not closure of those parent gates.
The new material-flux branch still translates a lumped load; it does not yet
include the rotating harness or resolved finite guide.

## Problem retained, not explained away

The zero-duty policy in `load_transfer_reference.run()` engages the brake, keeps
the clutch connected, and commands active zero duty. With the provisional
100,000 N m/rad gearbox stiffness it does **not** settle within its 0.5 s window:
current becomes small, but motor speed and gearbox torque remain non-quiet.
The policy therefore does not open the clutch. The retained failure is
`work/r13-load-transfer-zero-duty-v1/failure.md`. This diagnostic was not saved
as a complete source-bound campaign; do not describe it as one.

Zero electrical command is not zero stored torsional energy. Current alone
is therefore not a sufficient disconnect observation.

## New reference policy

1. Start from the previously verified preloaded motor-supported equilibrium.
2. Engage the brake while maintaining motor support for 1 ms.
3. Keep the clutch connected and smoothly reduce the gearbox twist reference
   with a quintic profile. Its duration depends on the assumed mesh natural
   frequency, with a minimum 50 ms ramp.
4. Derive a motor-current reference from the mechanical equation. Add explicit
   motor-current and speed feedback through commanded voltage, not artificial
   damping added to the physical equations.
5. Require simultaneous sampled magnitudes of current, motor speed and gear
   torque below 1 A, 1 rad/s and 1 N m for at least 10 ms.
6. Only then open the clutch, keeping the brake engaged, and simulate another
   10 ms. Failure to qualify leaves the clutch connected.

These thresholds are declared numerical reference criteria, not established
manufacturer limits or a human-use control specification. End-of-step samples
do not prove that every intermediate state satisfies the thresholds.

## Models and assumptions

The reference load is 120 kg person plus 40 kg carried mass represented as one
translating 160 kg body. The stiff cable has EA 2.5 MN, a pre-attached compliant
receiver, and a roughly 69.60 mm filled-drum radius. The brake capacity is the
assumed 150 N m reference; the clutch uses a 1000 N m numerical ideal-lock
capacity, not a selected purchasable clutch. The gearbox ratio is 16.

The 140 KV motor constant is retained. Winding resistance, inductance, gearbox
stiffness, loss coefficients, ratings and precise purchased variants are not
empirically qualified. In particular the approximately 100 A initial current
comes from provisional model values, not a verified permissible continuous
current. No part purchase or manufacturer feasibility claim follows from this
control experiment.

## Evidence and reproduction

The reduced locked-output model passes four stiffness cases (100, 10,000,
100,000 and 1,000,000 N m/rad), each at two controller timesteps. It checks
sampled current, brake demand, battery current and the quadratic energy balance.
It is an independently time-integrated controller reference, not an independent
physical model of the actual purchased hardware.

The full translating cable/current/brake model is exercised by:

```powershell
.venv-r39-check/Scripts/python.exe scripts/run_controlled_transfer_campaign.py --output work/new-transfer-campaign
.venv-r39-check/Scripts/python.exe scripts/plot_controlled_transfer.py --campaign work/new-transfer-campaign --output work/new-transfer-plot.png
.venv-r39-check/Scripts/python.exe -m unittest scripts.test_unload_controller_reference scripts.test_assess_implicit_supported
```

The campaign compares baseline and tighter numerical tolerance at identical
controller times, then halves the controller step and compares shared-time
current, speed and torque traces. Release times are compared separately because
the command event is sampled. Full heat-ledger endpoint comparison belongs to
the identical-time solver check, not mismatched release-time endpoints.

Each complete case saves a source-bound physical checkpoint and command history.
This is continuation **after** the completed policy. Restarting halfway through
the policy additionally needs reference preload, policy clock, dwell history
and phase; that stateful controller restart is not yet qualified.

The retained `work/r13-controlled-transfer-campaign-v1/summary.json` passes all
declared checks with unchanged sources. The complete sequence ends at 67.455 ms,
including 10 ms after clutch opening. Payout remains exactly zero at the retained
samples. Tightening solver tolerance changes the complete state by at most
3.11e-10; halving the control step changes interpolated current by 0.00414 A,
gear torque by 0.00410 N m and motor speed by 4.80e-5 rad/s. The sampled release
time is identical in this comparison. These are numerical comparisons within
the assumed model, not measurement error bounds for real hardware.

**Subsequent audit found a gate defect:** the original counter adds one timestep
on the first quiet sample, although the preceding interval is not known quiet.
An independently timestamp-based observation replay consequently refuses
permission before this run opens the clutch. The v1 numerical campaign passes
its original checks, but its dwell qualification is not accepted. The failed
replay is retained in `work/r23-transfer-observation-v1`. The next revision must
measure elapsed time from the first quiet observation and rerun the coupled
campaign; do not reduce the required dwell or increase the allowed telemetry gap.

The source-frozen experimental regression for this reference passes 380 tests
in `work/r13-controlled-transfer-regression-v1`. That count did not detect the
above cross-component gate defect and is not evidence that it does not exist.

### Timestamp correction

`work/r13-controlled-transfer-campaign-v2` passes the coupled campaign after
replacing interval counting with `transfer_observation_guard` timestamps.
The first qualifying sample starts, rather than completes, its first dwell
interval. The baseline now opens at 57.568542 ms; halving the control interval
changes release time by 56.568542 microseconds. Complete-state solver refinement
error is 1.97e-10. The independent exact-observation replay now agrees with the
opening time, and eight guard tests include the first-sample counterexample.

The replay campaign v2 still deliberately reports an overall failure: bounded
noise needs a later quiet decision, but the exact-input trace stops dense
observations at its earlier clutch opening. Its final observation follows a
10 ms gap and cannot establish continuous sampled dwell. The next test must
let uncertain observations actually delay the simulated decision; interpolated
or invented telemetry must not be used to fill that gap.

The common-mode false-zero replay also demonstrates a separate limit: lying
measurements with falsely declared zero error can permit opening while actual
torque remains large. This is retained as an unsafe-permission counterexample,
not labeled successful fault detection.

The subsequent physical noisy-supervisor campaign now passes at two control
timesteps; it waits for sufficient actual observations before opening. See
[disconnect observations](r23-transfer-observations.md) for results and the
remaining distinction between noisy supervision and exact inner-loop feedback.

## What still prevents a broader claim

- Initial conditions are preloaded equilibrium, not a startup or falling load.
- The brake is engaged under near-static conditions, not a dynamic emergency
  arrest with a real engagement delay or uncertain friction curve.
- Sensors are exact. Noise, bias, stale telemetry, timing jitter and common-mode
  faults need separate controller tests and integration.
- Active zero voltage after clutch opening is not an unpowered diode bridge.
  The separately verified diode component has not yet been joined here.
- Thermal endurance, realistic hardware current/voltage ratings, full travel,
  resolved guide geometry, rotating storage/body angular momentum and articulated
  harness behavior remain open computer work.
- Actual measurements are ultimately required, but they are **not yet the only
  remaining dependency**. This checkpoint is not a reason to stop at R34.

An additional comparison-audit repair now rejects different or missing brake
command metadata in `assess_implicit_supported.py`. Equal model parameters and
equal final states alone must not certify runs with different applied commands.
