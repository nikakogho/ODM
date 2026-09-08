# R13.d — evolving distributed free-span mesh campaign

All seven declared gates pass for the 2 ms closed, unforced, soft-material
reference. Runs use two, four and eight elements per free span at 50 us, followed
by eight elements at 25 us. All complete with positive guide contact.

Successive material-velocity field RMS differences are:

| Comparison | RMS difference |
|---|---|
| 2 to 4 elements | 0.0165381 m/s |
| 4 to 8 elements | 0.00633115 m/s |
| 50 to 25 us at 8 elements | 2.3595e-8 m/s |

The timestep effect is much smaller than the spatial effect. Mesh refinement
improves the field, but the remaining 0.00633 m/s spatial difference is not zero
and is not a certified peak-load uncertainty budget for the final design.

Maximum energy discrepancy is 2.49e-12 J, storage constraint gap 5.34e-15 m,
and momentum discrepancy 7.44e-14. Sources remained unchanged throughout.
Elapsed times were 16.8, 45.2, 168.2 and 349.9 seconds under concurrent work.

The same source baseline passed the 979-test full regression. Evidence is in
`simulation/results/r13d-distributed-evolution/summary.json` and
`simulation/results/r13d-contracted-inertia/full-verification/regression.json`.

![Saved distributed field comparison](../simulation/results/r13d-distributed-evolution/distributed-evolution.png)

This is actual evolution of owned free-span coordinates, not just interpolated
animation. It remains a short soft-material reference. Realistic stiffness,
slack/impact peak convergence, vector multi-turn contact, finite inventory ends,
the evolving articulated/electrical join and the supported-runtime seal remain.
