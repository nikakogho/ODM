# ALE material-flux reel and actual-current join

This is the next **experimental interface**, not closure of R13. It replaces
neither the original rotating/articulated model nor its retained failed mesh
gates. It deliberately starts with translating masses and a constant-radius
annular-storage approximation so material ownership can be checked separately.

## Shared mechanical state

The ODE owns carrier position/velocity, paid reference length and speed,
hook position/velocity, free-cell material gradients and velocities. Stored
mass is rho times (total length minus paid length). Free and stored material
share that one length coordinate; neither can be independently reset.

At the ideal outlet, incoming material velocity is carrier velocity plus
payout speed times the material gradient. The carrier receives traction and
the corresponding transported-momentum reaction. The reel equation includes
elastic material energy and the difference between stored circumferential
speed and free material speed. These terms are required by the moving-cut
energy port; they are not an arbitrary force added to make an energy plot pass.

The carrier has no orientation. The outlet is at its reference point. Storage
radius is constant in this substep. Noncentral guides, wound geometry, changing
radius, body/harness orientation and guide contact remain integration work.

## Counterexample and numerical boundary correction

The initial near-taut bidirectional campaign passed but a slack retrieval
perturbation created energy at 2.5e-5 W with no external power. The failure is
retained beside `work/r13-ale-flux-reel-v1/summary.json`. Clipping the boundary
transport correction together with radial tensile force removed a necessary
velocity-trace stabilization.

The revised interface separately reports **radial tension** and **numerical
outlet force**. The latter is rho times absolute material-cut speed times the
boundary velocity mismatch. It vanishes for a matching trace. Its work is
included in the numerical defect, never physical heat or guide friction. A
resolved real guide is not inferred from this boundary approximation.

The counterexample and 100 seeded slack/taut, payout/retrieval perturbations
now have nonnegative numerical defect within the declared roundoff bound.
The v2 50 ms campaign passes mass/linear momentum/geometry/energy checks and a
genuine half-maximum-step comparison. Finest paid-state difference is
4.13e-14; the numerical defect decreases from about 1.10e-4 J at 8 cells to
2.44e-5 J at 64 cells. Instantaneous global passivity is not proved by these
samples. Energy bookkeeping alone does not establish trajectory accuracy.

## Actual current and geared connection

`ale_reel_drive.py` reuses the existing R08 circuit network. The motor has a
finite inductive current; duty does not instantly become torque. The compliant
gear drives the reel through a **rigid connection in this substep**. Its output
inertia is added once to the reel inertia, not counted as a second rotor.
Motor, inverter, battery, dump, snubber, mesh and bearing heat remain physical
ledgers, separate from cable numerical defect. The fixed-orientation housing
reaction impulse is also retained.

The retained motor conversion is 140 KV. Other circuit and material parameters
are provisional defaults, not measured Flipsky/ESC/battery characteristics.
No current-limit controller, clutch, brake, automatic BMS events, receiver or
free body rotation is claimed for this join.

Four 20 ms duty/topology cases at two maximum timesteps pass fixed state,
energy, momentum and geometry checks in `work/r13-ale-actual-current-v1`.
Energy residual is at most 5.83e-10 J. Positive/negative duty produces approximately
+26.03/-26.03 A; after manual isolation at 10 ms, current continues to evolve
through the explicit snubber rather than being reset to zero. Case labels
"payout" and "retrieve" identify duty polarity, not completed useful travel.

The next gates are full source-bound continuation, guide/storage geometry,
actual clutch/brake events and longer/spatially refined cases. None requires
fabricating unavailable real measurements.

## Complete rigid-connection continuation

The source/runtime-bound checkpoint now retains all physical coordinates,
current, gear deflection, physical heat, signed numerical defect, the original
energy reference and the complete timed switch schedule. Missing fields,
rehashed physical corruption, changed sources and unsupported validity labels
are rejected. Two focused tests pass inside a fresh 313-test regression.

`work/r13-ale-continuation-v1` saves just before isolation at 10 ms, restores
and continues to 20 ms. Complete physical state, numerical ledger and clock
match the uninterrupted branch **exactly**. Energy discrepancy is 1.13e-8 J.
Tiny floating-point boundary intervals are explicitly advanced rather than
silently skipping across the command time. The checkpoint does not apply to
the new independent-rotor hybrid until that separate contract is verified.
