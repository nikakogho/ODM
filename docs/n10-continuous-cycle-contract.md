# N10 continuous service and adaptive transfer

Status: implementation checks passed; full physical cycles and their refinement
remain in progress. This is the existing supported one-line plant, not the
moving wearable or a hardware-qualified clutch/controller.

## Decision and retained counterexample

The first 6.096 mm worn-pad mission retained motor support but failed transfer:
its single holding check at 3.0 s saw zero capacity. Capacity subsequently
recovered above 76 N m at about 3.15 s. The failure is retained in
`work/n10-conditioned-campaign-v1`; it is not repaired by changing that receipt.
The useful change is to authorize unloading from actual holding state, with a
bounded waiting interval, rather than from one scheduled check alone.

`continue_n10_service_cycle` now uses `n10_transfer_timing.Transfer`. It allows
one extra second beyond the original four-second cycle. Actual authorization
starts the full 0.3 s unloading ramp; actual isolation must leave the full 0.7 s
holding observation. A late check cannot shorten either phase. If holding
never becomes admissible, unloading remains inhibited and the mission fails.
No brake capacity, stop tolerance, or energy tolerance is relaxed.

## Continuous state

A continuation loads the actual final checkpoint of a completed passing parent,
verifies its physical source hashes and matching final state, and retains the
absolute clock, current, mechanical state, thermal stores, gas inventory and
global energy reference. Re-engagement requires current, mesh-load, holding,
power and relative-speed guards. Only the commanded isolation flag changes.
The existing mode handler owns any same-clock clutch mode change and its work;
no fictitious time increment or state reset is added.

A bounded same-clock mode transition is allowed only for clutch/brake zero slip
with an actual mode change. Repeated nonprogress is an error. Fresh explicit
wear/heat/controller variants are separate experiments, never substitutions
inside an existing trajectory. A faulted parent is not automatically recovered.

## Acceptance and reproduction

Normal/refined tolerances are 1e-7 / 1e-8, 10 ms observation grid, existing
output limits, 1e-5 J global energy, 100 A current, unchanged stop/position gates,
and a 30-minute review budget per cycle including initialization/compilation.
Compare actual transfer/event clocks (1e-4 s), modes, observations and final
endpoints. A continuation pair shares its unchanged parent; it does not rerun
the prefix independently. Initial hot energy remains a constant owned offset.

```powershell
.venv-r39-check/Scripts/python.exe -m scripts.continue_n10_service_cycle --initial-variant worn_6mm --travel 0.4 --output work/n10-worn-adaptive-v1
.venv-r39-check/Scripts/python.exe -m scripts.continue_n10_service_cycle work/n10-sink-healthy-v2/final.json --output work/n10-continuous-retrieve-v1
```

Repeat each with `--tolerance 1e-8` and a fresh output directory; compare using
`scripts.compare_n10_service_cycle`. Do not label an incomplete or failed
nominal cycle as successful because its numerical comparison agrees.

## Implementation checkpoint

- `work/n10-cycle-continuation-tests-v4`: nine tests pass, sources unchanged,
  125.648 s. Includes actual parent re-engagement and physical progress from
  4.0 to 4.002 s, guard/state-preservation checks and transfer timing checks.
- `work/n10-cycle-comparison-tests-v1`: eight tests pass, sources unchanged,
  0.268 s. Rejects wrong parent/controller, missing samples, inconsistent hold
  duration, failed runs, changed endpoints and divergent authorization times.

These are implementation checks, not yet complete adaptive-wear or repeated-duty
results. Earlier failed test receipts remain; N10 and N09 remain open.

## First physical results

The worn-pad adaptive normal run passes through 4.145397969 s (538.619 s wall).
A fresh process replays its actual isolated 3.445397969-to-4.145397969 s tail:
70 intervals, exact all-state endpoint match, maximum interval energy error
1.164e-10 J, 157.774 s wall. The restart tool's five focused checks also pass
(`work/n10-cycle-restart-tests-v1`, 0.879 s). This checks the actual delayed
completion, not the old 4.0 s scheduled endpoint. Full refinement is pending.

The healthy descent's actual endpoint continues into retrieval through 8.0 s
with every single-run gate passing (`work/n10-continuous-retrieve-v1`,
622.838 s). Retrieval changes paid length by -0.398711127 m, leaving a net
+1.422268 mm against the original start. Its refinement remains pending.
The two-cycle store audit passes: no heat, current, gas or clock reset; total
chemical consumption is 1,627.400 J, net air export 0.781937 g, and model motor
temperature reaches 300.1095 K. Gas conservation discrepancy is below 3.5e-18 kg
and thermal partition discrepancy below 1e-9 J. These two cycles are not an
endurance rating or a calibrated temperature prediction.

The first audit-tool test run exposed two serialization assumptions: chemical
capacitance is a derived property, not a stored JSON field, and the older sink
receipt names its common energy origin `initial_accounted_energy_J`. The audit
now derives capacitance from the stored Ah/voltage interval and explicitly
supports those two known energy-origin field names. Four source-frozen checks
pass (`work/n10-cycle-chain-tests-v2`, 0.624 s); failed V1 remains retained.

An additional continuation restriction is identified, not silently bypassed:
the old schedule accepts only 10 ms-grid start epochs. The adaptive worn cycle
ends off that grid. Before continuing such a cycle, accept an arbitrary finite
absolute epoch while retaining grid-aligned *relative durations*, test time
translation, and preserve source provenance. Never round the physical clock.
This does not affect the completed healthy 4-to-8 s run, but prevents claiming
general adaptive repeated duty yet.

The adaptive worn-pad refinement now also passes (759.655 s). Its comparison
passes all outputs, final endpoint, mode sequence and actual phase clocks over
415 common samples: maximum paid-length discrepancy 4.170e-11 m, current
5.279e-7 A, event time 5.418e-10 s, and transfer time 3.833e-10 s. Thus the
bounded retry fixes the retained one-shot timing failure in this declared
worn-pad plant; it does not restore insufficient initial holding capacity.

The chain audit now additionally checks each final checkpoint's integrity and
exact final-state match, and requires every occurrence of a source hash to
match rather than overwriting an earlier mismatch. The V2 real audit remains
passing with the same physical numbers.

## Retrieval pair and next-cycle inhibition

The continuous 4-to-8 s retrieval refinement completes in 911.884 s. Its paired
comparison passes all outputs, modes, actual phase clocks and endpoint:
maximum paid-length discrepancy 6.914e-12 m, current 3.287e-7 A, event time
1.903e-10 s. A fresh-process isolated 7.30-to-8.00 s replay exactly matches
the uninterrupted final state (150.111 s, 70 intervals). This seals the declared
second cycle, not repeated endurance.

The attempted return descent is inhibited before movement. At the real 8 s
parent endpoint, relative clutch speed is 0.013861693 rad/s, above the declared
0.001 rad/s engagement guard; current, mesh, brake capacity and power checks
pass. `work/n10-continuous-return-v1/rejection.json` records the observed CLI
rejection; it is not a trajectory receipt. Residual rotor velocity is not reset
and the speed threshold is not raised. A two-second maximum physical held-wait
probe, 10 ms guard checks and a 600 s wall budget, tests whether the existing
plant can become admissible before another cycle. That result remains pending.

The off-grid epoch correction is prepared separately as `n10_absolute_schedule`.
Its first translation test detects a floating-point boundary-side error in
the inherited command switch. The correction evaluates command phase relative
to the actual epoch and maps only values within eight floating-point ulps of
the three command boundaries to the boundary. No physical state/time changes;
a point 1e-7 s before the switch still uses the previous branch. Thirteen
translation/legacy/timing checks pass (`work/n10-absolute-schedule-tests-v2`).
It is not yet installed in the running physical driver.

For installation, `n10_completed_parent_provenance` prepares a narrow completed-
controller handoff: only the exact generator hash archived at `9704137` may
differ. Every physical model/runtime source must still match, including the
inner restart envelope. Original history and source receipts stay unchanged;
this is a new controller following a completed parent, not replaying the old
history with new code. Seven helper checks pass; actual handoff integration
and physical continuation are still required.

## Hot-brake pair and bounded waiting counterexample

The explicitly initialized half-capacity hot-brake case completes at both
tolerances (528.643 / 759.889 s wall), and its 401-sample comparison passes.
Maximum paid-length discrepancy is 1.414e-11 m, current 5.684e-7 A and event
time 5.273e-11 s. The 100,000 J initial thermal offset is retained; the fade
curve/temperature are provisional sensitivity inputs, not PFS duty ratings.
Both runs use the archived pre-absolute-epoch generator at `9704137`.

The unchanged re-engagement guard remains unavailable at every 10 ms sampled
check during the full two-second physical wait. `work/n10-reengagement-wait-v1`
completes the waiting experiment in 187.467 s with unchanged sources and no
energy failure, but **does not pass readiness**. At 10 s relative clutch speed
is 0.003675282 rad/s. Its sampled gear velocity changes sign, so this is
backlash/rotor oscillation, not simple monotone coasting. Sampling may miss
brief zero crossings; that is not a justification for assuming a finite-time
real clutch could engage there. The next meaningful issue is synchronization
and finite actuator behavior, not resetting speed or repeatedly adding waits.

The absolute-epoch schedule and narrow historical-controller handoff are now
installed in the service driver and comparison/restart readers. Nineteen
integration/legacy checks pass, sources unchanged, 133.628 s; eight additional
handoff/translation checks pass in 1.044 s, including the actual source-bound
worn-pad endpoint and unchanged physical state at its off-grid timestamp.
The inner physical restart still requires exact current sources. The optional
initial variant label now survives continuation along with its physical model
and controller loss fraction. These changes do not solve the failed rotor
readiness guard; no third movement is claimed. Fresh zero/double loss-estimate
cases are running on this new generator.
