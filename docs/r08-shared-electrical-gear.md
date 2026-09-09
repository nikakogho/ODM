# R07/R08 shared-state electrical and compliant-gear substep

Status: verified opt-in fixed-housing block, **not** final R07/R08 acceptance
and not connected to the projectile, reel or supported body yet.

## What changed

The previous electrical and geared-motor components each had their own motor
rotor. Calling both sequentially as if they were independent would duplicate
that physical inertia or lose the feedback through it. The new
`simulation/src/odm_sim/r08_geared_circuit.py` has one current, one motor rotor,
one distinct output rotor, one compliant mesh deflection, one finite DC bus
and one battery charge surrogate. Gear ratio transforms torque and speed,
not an extra stored copy of the motor's energy.

An implicit midpoint solve advances all six coupled coordinates together.
Copper, inverter, battery, dump, snubber, mesh and bearing heat are separately
integrated. Output load work and fixed-housing reaction impulse are explicit.
No prescribed speed, equilibrium reset or energy correction is applied.
The equivalent DC motor convention retains 140 KV but is not a calibrated
ESC phase-current model. All electrical, inertia and mesh constants remain
provisional inputs.

## Tests and retained failed attempt

- 1,000 seeded randomized one-step energy and angular-momentum balances.
- Passive matrix check for all eight combinations of supply, dump and
  motor-isolation topology; analytic static torque-ratio equilibrium.
- Independent matrix-exponential time solution; halving the timestep reduces
  state error by approximately four, as expected for midpoint integration.
- Back-driving, finite-current isolation, latched BMS, malformed inputs,
  deterministic state/ledger restart, and sustained small electrical updates.
- Four two-second campaigns, each at 100 and 50 microseconds: powered motion,
  battery contactor opening, motor isolation into a snubber, and back-driving.

The first campaign failed the predeclared 10-microjoule numerical energy gate
for powered and back-driven cases. Finer timesteps made it worse. The cause was
roundoff from solving for a large absolute battery state on every tiny step,
not missing physical dissipation. Solving the same midpoint equations for
increments fixes this without modifying thresholds or adding heat credits.
`r08-geared-campaign-v1` is retained with its failures; corrected
`r08-geared-campaign-v2` passes all unchanged numerical gates.

The corrected worst energy residual across the eight runs is 5.85e-8 J.
Opening the battery contactor leaves the finite bus connected to the inverter;
isolating the motor instead moves its current into the modeled snubber. Their
different output motions are intentional. In particular motor isolation does
not magically hold the load: the isolated case reverses under its applied load.

## Important omissions and next join

This block has **zero backlash**, a linear compliant mesh and fixed housing.
It records heat but does not yet feed temperatures back into resistance or
derating. It does not model control-power loss/diode rectification; that remains
in the standalone R08 component and must be integrated before fault claims.
The BMS and dump evaluate thresholds at step boundaries, so event refinement
is still required. There is no current-command controller in this block: PWM
duty is the explicit input, not a guarantee of a commanded torque.

Next, the output port must join an actual clutch/brake/reel topology without
duplicating output inertia or imposing inconsistent work on either side.
Housing impulse must become a body reaction for a moving housing. The current
tests do not close that work, thermal endurance, mechanical feasibility,
human-load performance, or empirical validation.
