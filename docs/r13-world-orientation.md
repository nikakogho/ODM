# R13.d — world orientation and hybrid coordinate continuity

Status: six targeted tests, all ten evolving-campaign gates and a full
**956-test regression** pass (zero failures/errors/skips, exact test IDs,
unchanged source manifests; 315.3 seconds). This is not the R13 supported-runtime seal.

The closed storage/rope reference used a rotation vector with a chart boundary
near 180 degrees. That boundary was numerical, not a mechanical stop. The new
owned state stores a unit quaternion and world angular velocity. At each force
evaluation it expresses the same geometry and velocities in a frozen inertial
basis aligned with the current carrier. Linear velocities are rotated, **not
subtracted from carrier velocity**. Thus no fictitious moving-frame forces are
introduced. Material coordinates, rotor angles and all energy ledgers survive
unchanged.

The hybrid wrapper holds that basis fixed throughout each macrostep, including
every RK stage and localized friction event. On return it converts the same
positions, physical velocities and orientation back to the world representation.
External world torque is mapped through the rotation-vector Jacobian at each
stage; treating that canonical torque as constant would be incorrect. Pure
state-dependent force evaluation is supported; stateful callbacks are not an
acceptable substitute for owned physical state.

## Checks

- Twelve randomized chart/world comparisons with translated geometry, nonzero
  orientation and gravity compare accelerations, energy, momentum and power.
- Orientations on both sides of pi, at 2 pi and at 17 pi remain admissible;
  opposite quaternion signs give the same physical accelerations.
- A trajectory actually crosses pi without stopping at the old chart boundary.
- Constant force callbacks reproduce the existing hybrid step exactly.
- Arbitrary-pose world-force evaluation and full JSON restart reproduce the
  next step exactly; tampered snapshots are rejected.

Snapshots are bound to model/contact configuration, source files, NumPy and
SciPy versions. The quaternion is saved, not reconstructed from a preferred
rotation-vector branch on restore. A small-angle sinc quaternion conversion
avoids treating tiny but nonzero rotation vectors as invalid axes.

## Remaining production assembly

The two 0.4 ms runs use 10 and 5 us steps with 1e-12 s event localization.
Both cross pi, arrest the rotor, resolve the contact events and reproduce
full mid-run JSON restarts exactly. Final velocity difference is 6.99e-15;
energy discrepancy is at most 5.56e-14 J and storage constraint gap 6.55e-15 m.
These are roundoff-scale comparisons, not a measured convergence order.
Runtime was 142.8 and 208.7 seconds including restart replay, under concurrent
regression load. They are not realistic-duration or hardware-qualified runs.

The original summary serializer rejected a NumPy Boolean after both raw runs
were saved. A separately hashed analysis script finalized the intact raw data,
preserving the original run-script hash. This reporting failure and recovery
are recorded in `simulation/results/r13d-world-orientation/summary.json`.

![Saved orientation and event evidence](../simulation/results/r13d-world-orientation/world-orientation.png)

The material reference must expose its pre-constraint inertia and force balance
so storage, cable, rotors, articulated body and support reactions can be solved
together. A projected free-carrier acceleration is not sufficient: imposing
the body joint afterward would otherwise change guide pressure without feeding
that change back into friction.

For each mounted line, embed its generalized mass matrix and force vector into
the common world-velocity layout. Count carrier base mass/inertia once, wound
material once, and each explicit rotor's absolute spin once. Add joint and
storage constraints to one solve. Guide pressure then depends on that same
solved acceleration, including the joint/support reaction.

The current reference is still low-order in the outer free spans, has inventory
domain guards rather than resolved finite-end impacts, and is computationally
expensive. None of those limitations is removed by quaternion coordinates.
They remain explicit R13 work before enabling the actual supported runtime.

The old Stage 10B candidate also specifies six loaded capstan turns. The present
spatial reference accepts less than one circular turn; simply increasing its
angle would superimpose strands. A multi-turn route needs axial pitch/clearance,
correct curvature and rotor-surface velocity, and a converged material/contact
field. The old 25 m multilayer storage candidate likewise cannot be represented
by silently exceeding the new single-layer helix capacity. These are geometry
integration gaps, not reasons to substitute an unrelated overhead/short-rope
case for the actual forward-wall supported configuration.
