# N10E.2c bounded power-loss campaign

`work/n10-power-loss-campaign-v1` is sealed: eight physical runs, four passing
normal/refined comparisons, unchanged sources, 1,932.705 s total wall time.
All cases use the same freshly generated 0.4 s motion checkpoint, inject
declared power-state changes at 0.8 s, and end at 1.3 s. They are diagnostics,
not complete missions, actuator ratings or settled-stop qualifications.

| Case | Observed maximum downward travel after 0.8 s | Final payload velocity (down positive) | Final drum brake | Added brake heat |
|---|---:|---:|---|---:|
| Control | 0 m | -0.04465 m/s | Released | 0 J |
| Pilot loss | 0 m | -0.18115 m/s | Held | 0.7941 J |
| Combined pilot/inverter loss | 0.04649 m | -0.29553 m/s | Held | 42.2106 J |
| Inverter-only loss | 0.70758 m | +2.29826 m/s | Released | 0 J |

The inverter-only case already violates N01's provisional 0.15 m fault-descent
limit; it is not merely an incomplete hold. Actual passive regeneration raises
the final bus to about 62.30 V but does not arrest the load. In the pilot-only
case the powered reference controller keeps requesting retrieval against the
brake. That is not the intended final fault policy. Both identify required
interlock/control work, rather than being reclassified as safe by a software
alarm or successful numerical solve.

The combined case extinguishes current at 0.80074347 s, starts brake reaction
at 0.88774149 s and locks the drum at 0.95987388 s. The payload continues moving
and goes slack/re-tensions. Its independent check is documented in
[the post-loss oracle](n10-post-loss-slack-oracle.md). No physical rope damping
has been invented to remove that result.

The largest numerical differences occur for inverter loss: paid speed
0.00052982 m/s, current 0.0017477 A, bus 0.0005864 V, event time 4.6474e-6 s.
All are below the predeclared comparison limits. The other three pairs are
tighter. These are temporal checks of the supported one-cell model, not
spatial convergence, measured uncertainty or confirmation of a bought VESC.

## Required next intervention

An inverter failure must not leave the brake released indefinitely. First
screen explicit 20 ms and 100 ms fault-to-pilot-trip delays, preserving current,
valve, pressure, motion and thermal state. Those delays are prospective
sensitivity inputs, not measured hardware bounds or a built fault detector.
Retain the unprotected counterexample and compare the candidate at both
tolerances before claiming numerical agreement. Report displacement, brake
work, loads and remaining motion separately; drum capture alone does not
satisfy the settled-load criterion.

N12 must replace the assumed trip with a specified signal path, detection
latency, supply/relay behavior and missed/spurious trip cases. A motor-control
software flag is not automatically proof that an independent brake circuit
will operate. Failed exhaust or brake mechanics can defeat an electrical trip;
those combinations remain N14 obligations. No human-only blocker is asserted.

## Delay sensitivity and post-lock bounds

Both the 20 ms and 100 ms trip pairs now pass their temporal comparisons.
The four-run campaign is sealed with unchanged sources, 1,134.611 s total
wall time (`work/n10-interlock-campaign-v1`). The larger 100 ms pair differs
by at most 2.79e-5 m/s paid speed, 8.33e-5 J brake heat and 2.04e-7 s event
time. Its physical drop-limit failure remains a failure despite this agreement.
`n10_held_orbit_bounds.py` independently derives conservative one-cell turning
points from energy, rather than extending the costly simulation or sampling
the apparent peaks. It first requires the saved post-lock trace to agree with
the piecewise harmonic/ballistic oracle. Nine focused tests pass, including
whole-period return, taut and slack limits, turning bounds and domain rejection.

| Assumed fault-to-pilot-trip delay | Drum lock time | Maximum post-lock downward excursion from fault position | Post-lock peak tension | Sustained oscillation period |
|---|---:|---:|---:|---:|
| 20 ms | 1.00520 s | 0.06857 m | 2449.83 N | 0.14105 s |
| 100 ms | 1.11968 s | 0.20316 m | 3531.99 N | 0.18093 s |

Fault time is 0.8 s. These are exact-in-model *post-lock* bounds, not maxima
over the preceding braking interval or distributed-cable predictions. Both
orbits include slack. The 100 ms assumption fails the provisional 0.15 m drop
limit even after capture; the 20 ms assumption survives this one bound but
still does not settle. Neither is a qualified real detection latency.

Without a dissipative load path, the energy above equilibrium (3.3555 J and
12.9117 J respectively) is conserved. Merely running these same undamped
cases longer cannot demonstrate settling. A damping/control/material proposal
must be explicit, physically owned and tested as a new candidate; no damping
will be fitted just to make this trace pass. Real rope/harness dissipation and
distributed modes remain N09/N11 inputs and uncertainty questions.

Receipts: `work/n10-trip-20ms-orbit-v1`, `work/n10-trip-100ms-orbit-v1`,
`work/n10-orbit-bound-tests-v1`. Independent trajectory agreement is better
than 1.30e-9 m / 5.83e-8 m/s for these saved tails. The ideal clutch stays
engaged; a power-opening catalogue substitution requires a new joined test.
