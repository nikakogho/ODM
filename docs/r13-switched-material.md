# R13 localized electrical switching

Status: common-state electrical event substep, not the R13 supported-runtime seal.

The joined solver now distinguishes PWM, motor isolation/snubber, passive diode
conduction and open motor branches. Battery-current limits latch BMS opening;
the dump resistor has explicit engagement/release hysteresis. Mechanical
friction events remain inside the same evolving body/material/rotor state.

Within an event bracket the old smooth topology is extended only to the upper
bracket boundary, then the discrete branch is changed. Diode-current extinction
projects its tiny residual current to zero and records the associated energy
change as **electrical projection work**, not heat. An internal localization
probe is rejected as a public accepted trajectory.

## Evidence

Five coupled tests cover extinction/restart, BMS opening, dump engagement and
release, open-to-diode conduction, command loss versus power loss, independent
event/timestep refinement and snapshot rejection. Separate topology tests cover
both current and speed signs and the passive conduction directions.

The frozen-input campaign has four two-microsecond power-loss trajectories:
1/0.5 microsecond timesteps and `1e-11`, `1e-12`, `1e-13 s` event tolerances.
All nine gates passed; all midpoint restarts replayed exactly. Successive final
packed-state differences were `2.22e-16`, `3.55e-15`, `3.55e-15`.

The finest extinction bracket was approximately
`[0.191631436348, 0.191631495953]` microseconds. Its residual-current projection
work was `-1.09e-21 J`, down from `-1.83e-17 J` at the coarse event tolerance.
Combined energy error stayed below `1e-8 J`. Input parameters, initial state,
controls, fixture/scenario/implementation hashes and runner hash were saved
**before** the campaign, then checked unchanged afterward.

Evidence: `simulation/results/r13d-switched-material/campaign/inputs.json`,
`summary.json`, raw partial output and inspected `switching.png`. Full regression
passed **1010 tests**, no failures/errors/skips, exact execution/discovery IDs
and unchanged sources in 309.3 seconds. Its evidence is under
`simulation/results/r13d-switched-material/full-verification`.

## Remaining limits

These are provisional circuit thresholds, not measured VESC firmware behavior.
Controls are constant within each requested interval; command scheduling and
sensor feedback remain later integration work. The campaign is short and uses
soft cable. It does not qualify long-duration faults, realistic-stiffness
supported motion, finite inventory boundaries, multi-turn traction or the
mechanically latched disconnecting limiter. R13 remains open.
