# Directional cable flux in the actual-current interval solver

The adapter changes only interior numerical dissipation. Its central stress and
ALE transport terms cancel algebraically against the original flux, avoiding
subtraction of large nearly equal stresses. The mechanical constitutive law,
outlet, stored mass, annular inertia, circuit, brake and clutch remain unchanged.
Energy-rate differences are recorded as numerical defect, never force feedback.
It is a distinct, unpromoted backend, not a silent change to saved supervisors.

Four focused tests pass, including 40 seeded soft/full-stiffness comparisons
against the previously tested uncompiled directional equations, axial full-drive
recovery, tiny gradient increments, no global mutation and one complete interval.

`work/r13-directional-transverse-v1` passes five fresh 10 ms runs: 16/32/64 cells,
half timestep and independent BDF. The cable has EA 2.5 MN and density 0.015 kg/m,
with two smooth sideways velocity disturbances. The 160 kg carrier is brake-held;
the motor is electrically energized but mechanically disconnected.

Finest coarse/fine cable-velocity RMS discrepancy is 0.0008584 m/s (initial
disturbance amplitudes 0.02 and 0.01 m/s). Endpoint mixed-state discrepancy is
3.78e-5, and brake-torque discrepancy 5.57e-5 Nm. The independent timestep/solver
complete-state difference is 4.14e-9, and maximum energy discrepancy 2.10e-9 J.
All declared gates, four tests and unchanged-source checks pass.

This is **not powered retraction**: energizing a disconnected motor does not
prove load transfer. Connected powered transverse motion is the next check.
Neither this result nor vertical mesh agreement qualifies slack pickup, moving
guides, rotating storage/body/harness, long duty or real hardware.

## Connected powered disturbance

`work/r13-directional-powered-transverse-v1` now repeats the five settings with
25:1 gearing, actual preloaded current, clutch connected and brake disabled.
All runs actually retract material and lift the carrier, but the 10 ms duration
means this is only a tiny initial movement, not useful travel. The four tests,
unchanged-source, energy, mode, mesh and independent-solver gates all pass.
Finest cable-velocity RMS difference is 0.0008578 m/s; load-port torque difference
6.56e-5 Nm; complete-state time/solver discrepancy 2.00e-9. Maximum energy
discrepancy stays below 4.08e-9 J. No numerical gate was loosened.

A fresh 0.7 s controlled rise/stop extension at 16/32 cells now passes using
the same 25:1 candidate, disturbed transverse cable and existing controller.
Its additional prospective checks include actual modeled current below 100 A,
final height within 2 mm of 30 mm and quiet powered stop. It will retain actual
physical cable snapshots for visualization. Receipt:
`work/r13-directional-controlled-motion-v1/summary.json`; all ten gates pass
with unchanged sources. Maximum paired height difference is 1.650e-7 m,
vertical-speed difference 5.283e-7 m/s and current difference 0.000301 A.
Both runs finish near the 30 mm target with quiet powered stops. The actual
current screen passes without changing the original controller command clamp.
This remains a fixed-orientation carrier with exact-state feedback, not a
rotating harness, a thermal duty qualification or validated real current limit.

![Saved lift, signed current and sideways cable positions](../work/r13-controlled-spatial-visual-v1/controlled-spatial-motion.png)

The bottom plots show actual X/Z coordinates at saved times, in millimetres;
they are not a geometrically scaled drawing. Reconstructed cable endpoints
agree with stored endpoint positions to 2.67e-15 m. The disturbance largely
decays before the manoeuvre ends, so this is not a sustained lateral-load test.

The source-frozen experimental regression including this adapter passes
**514 tests**, zero failures/errors/skips, in 638.53 seconds
(`work/r13-directional-drive-regression-v1`). The newer fixed-material body
adapter and open-inventory carrier algebra have separate focused tests and are
not included in this count.
