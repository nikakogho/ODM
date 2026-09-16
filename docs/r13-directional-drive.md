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
