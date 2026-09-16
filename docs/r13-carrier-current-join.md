# Rotating cable, electrical drive and clutch/brake interfaces

## Actual-current checkpoint

`work/r13-carrier-current-join-v1/summary.json` passes twelve prospective gates,
four focused tests and unchanged-source verification. Ten fresh 5 ms runs cover
8/16/32 cells, half timestep and independent RK45/DOP853, each with powered and
isolated-snubber electrical topology. The material remains the deliberately
soft EA100 interface fixture, not the intended full-stiffness line.

The actual current reaches 8.22023 A in the powered fixture; the isolated motor
ends at -0.15871 A from back-EMF through the snubber. The carrier genuinely
rotates; housing reaction is in its equations rather than a recorded impulse
that leaves the body orientation fixed. Maximum energy discrepancy is 3.85e-9 J,
angular-momentum discrepancy 6.78e-10 kg m2/s, and endpoint mesh difference
2.475e-8 in mixed coordinate/rate components. Full-state time/solver difference
is 6.40e-14. These short runs have **open clutch and brake** and do not show
motor-driven load retrieval.

The electrical/gear law is reused from R08. Motor and output-rotor inertia are
owned once in the rotating mechanical mass matrix; inconsistent duplicate
parameter values are rejected. Mesh deflection is the actual relative-angle
difference, not a separately drifting state. Seven electrical heat channels
and separate clutch/brake heat channels are retained.

Instantaneous Coulomb forces use the complete rotating mass response, not the
earlier two-scalar-inertia approximation. Tests recover that older model when
orientation is truly constrained; randomized rotating states check power for
powered, isolated, battery-disconnected and dump topologies. A motor-torque test
checks nonzero housing acceleration and no spurious external angular impulse.

## Exact lock coordinates: bounded gate passed

`carrier_static_ports.py` implements the existing analytic clutch/brake
coordinate map for the new nine-coordinate inventory. Three focused tests
check the original map, its complex-step Jacobian, the full inertia projection,
agreement with instantaneous Coulomb loads and refusal to erase initial slip.

`carrier_locked_interval.py` integrates only a fixed locked phase. It uses
algebraic constraints, so a held brake cannot creep and a locked clutch cannot
acquire relative angular drift. Capacity crossings fail rather than silently
continuing. It does not localize events, capture slipping rotors, or provide a
general hybrid continuation policy.

Initial test failure and repair: the independent RK45 check produced a negative
**intermediate trial** heat accumulator, despite nonnegative heat rates. Heat
does not enter this model's forces. Physics evaluation now uses the unchanged
valid initial passive ledgers, while all actual heat increments are integrated
and retained for final validation. No heat rate or force is clipped to repair
an energy discrepancy. All three interval tests then pass, including independent
solver refinement and capacity rejection without mutation of input state.

The fresh `work/r13-carrier-locked-v1` campaign now passes all seven gates and
ten focused tests with unchanged sources. Nine 5 ms trajectories cover clutch,
brake and both locked, 8/16 cells and independent RK45/DOP853. Maximum lock
error is 1.12e-16 rad/s, endpoint closure 2.23e-16 m, energy error 4.66e-10 J,
endpoint mesh discrepancy 4.37e-8 (mixed coordinates/rates), and complete-state
time/solver difference 6.78e-15. This is still a short smooth-phase check, not
a lock/release event campaign.

Still required: longer fixed-mode campaigns, event localization and restart,
full-stiffness practical integration, loaded powered travel with rotation,
finite guide, articulated body/harness, sensor/actuator faults, and physical
parameter calibration. Neither this checkpoint nor the earlier rise/stop
fixture closes R13 or R40.
