# Connected clutch in implicit intervals

The interval model can now select both clutch and brake capacities. For a
static clutch, the gear output velocity is algebraically reconstructed as
`paid_speed / current_radius`; it is not integrated as an independent drifting
coordinate. The shared Coulomb force solve still supplies the coupled
acceleration and changing-radius constraint. For slipping or disconnected
clutches, the independent rotor state remains present.

The instantaneous physical equations are unchanged. A focused 100 microsecond
stiff-cable test recovers an independently integrated rigid-coupling reference,
with the same winding and actual-current network, under its declared 1e-6
complete-state bound. A motor-command ablation changes reel speed through the
connected clutch, not merely an electrical heat ledger. The effect is small
at this short duration and is not a demonstration of sustained lifting.

The 1000 N m clutch capacity in that test is an ideal-lock recovery parameter,
not a hardware choice. Gear ratio, mesh stiffness, inertia, losses and circuit
parameters remain provisional. In particular the inherited 100 N m/rad mesh
stiffness must not be treated as a verified commercial gearbox property.

The source-bound interval checkpoint retains nonzero clutch command capacities
and the independent physical rotor state. Existing snapshots remain tied to
their original source hashes. Internal clutch events and complete hybrid
checkpoint continuation still require their own checks.

The weak-clutch sign-reversal campaign now passes two explicit resolutions and
two implicit tolerances. The clutch changes from positive to negative slip,
without falsely sticking, at 42.2693 microseconds. Complete-state difference
is 4.07e-9 and event-time difference 4.72e-13 s; energy error is 1.17e-10 J.
See `work/r13-flux-clutch-event-v1/summary.json`.

The full experimental checkpoint passes 357 tests, unchanged sources, no
failures/errors/skips, in 179.979 s. Report:
`work/r13-flux-clutch-regression-v1/summary.json`.
