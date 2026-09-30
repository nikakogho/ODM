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
