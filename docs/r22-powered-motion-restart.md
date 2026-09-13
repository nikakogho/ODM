# R22.a — powered-motion controller-boundary restart

## Problem and implementation

The previous runner saved the physical model and command history, but could not
resume its controller. Reinitializing that runner would rebuild an equilibrium
and restart the acceleration profile. That is not continuous operation.

`body_motion_restart.py` now seals the original physical continuation together
with the controller parameters, exact saved gains, support feedforward, planned
duration, deceleration time, timestep and persistent maximum energy error.
The physical continuation already retains the original energy reference, event
history, circuit state, mechanical state, modes and numerical configuration.
The additional seal binds the controller/runner/fixture sources as well.

`body_retrieval_reference.run` accepts `pause_at` and a serialized `resume`
session. Only fixed controller boundaries may be used as intermediate pauses.
Absolute tick times are `tick * dt`, not repeatedly accumulated floating-point
increments. A non-grid final horizon is allowed but cannot subsequently extend
the sealed plan. On resume, no physical initialization or controller-gain solve
occurs. The reference uses the retained absolute physical clock.

The returned trace contains the current invocation only; concatenate invocation
traces for full playback. The session retains the complete command/event history
and the original energy reference. Wall-clock runtime budgets apply per
invocation; command-count budgets remain cumulative. This is not a hard global
wall-clock quota. Digests detect accidental modification and source drift, not
malicious authorship or a claim that an input was measured.

## Prospective validation

- Exact full-state, session, command-history and trajectory equality between
  uninterrupted and split nonlinear runs.
- Repeated JSON serialization/resume, including a partial final tick.
- Rejection of changed settings, bad clocks, off-grid/backward pauses, incomplete
  schemas, source drift, corrupt digests, duplicate JSON fields and nonfinite data.
- Separate **constant-state supervisory stub** test across 0.2 s acceleration,
  0.3 s deceleration start and 0.5 s deceleration end. This tests scheduling only;
  it is explicitly not physical evidence for those phases.
- Fresh 20 ms nonlinear campaign at dt/tolerance combinations
  (0.2 ms, 1e-8), (0.1 ms, 1e-8), (0.2 ms, 1e-10), restarting at 6 and 14 ms.
  Exact restart equality is required separately at each setting. This is not a
  spatial convergence test or a substitute for comparing physical accuracy.
- Sampled accounted-energy error below the existing 1e-6 J bound.
- Full source-frozen experimental regression.

Run with a fresh output directory:

```powershell
.venv-r39-check/Scripts/python.exe scripts/run_body_motion_restart.py --output work/NEW-restart-campaign
.venv-r39-check/Scripts/python.exe scripts/run_rotating_regression.py --output work/NEW-restart-regression
```

## Scope boundary

This extends restart support for the existing preloaded, translating, four-cell
powered-motion reference. It does not implement startup from a brake, restart the
brake-supervisor dwell timer, establish noisy-sensor control or close R22/R24.
The new absolute-grid scheduling changes roundoff-level interval partitioning;
historical long stopping runs are not relabeled as fresh results of this revision.
Long nonlinear phase-boundary restart and full stopping requalification remain
required when this policy is joined to the operational supervisor.

## Results

`work/r22-motion-restart-v1/summary.json`: all three numerical settings pass
exact physical checkpoint, policy/history and concatenated trajectory equality.
Maximum sampled energy error is 2.678e-9 J. Sources remained unchanged; campaign
elapsed 128.6 s while the separate regression also ran (not a serial benchmark).

`work/r22-motion-restart-regression-v1/summary.json`: **441 tests pass**, zero
failures/errors/skips/expected failures, unchanged selected sources, 207.5 s.
This includes 13 new restart tests. Startup-preload work is a separate subsequent
checkpoint, not implicitly included in this 441-test manifest.

Final dependency audit: both older powered-motion campaign launchers now obtain
their manifest from the complete controller-session source closure. A regression
test checks that neither can omit the new restart module. No physical source
or numerical policy changed in this audit. The final expanded regression at
`work/r22-r24-final-regression-v1/summary.json` passes **448 tests**, zero
failures/errors/skips/expected failures and unchanged selected sources (208.6 s).
