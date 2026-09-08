# Stage 12A-3: material transport and guide control-volume checkpoint

## What this implements, and what it does not

This checkpoint adds an actual time-stepped conservative transport substep,
moving material-cut force/energy ports, and a steady guide reaction benchmark.
It does **not** yet join the transport substep to the elastic-force integrator.
The supported person/drive timeline is unchanged. No hardware prediction or
full Stage 12A-3 completion is claimed.

The reference coordinate `s` measures unstretched cable length. A moving cut
`s = a(t)` has physical velocity different from the cable passing through it:

```text
material velocity = cut velocity - (dx/ds) * da/dt
outward reference flow q = -normal * da/dt
mass outflow = rho * q
momentum outflow = rho * q * material velocity
energy outflow = q * (rho * |material velocity|² / 2 + strain energy per reference metre)
net energy input = traction dot material velocity - energy outflow
```

`normal` is -1 at the lower material label and +1 at the upper label.
`dx/ds` includes stretch; it is not a unit tangent. Density is per unstretched
metre. The ports currently exclude gravity potential, damping and torsion.
These are explicit benchmark limits, not terms silently assumed negligible
in the final simulator.

This is a cable-coordinate application of moving-control-volume conservation,
not a new physical law. Background: [MIT control-volume conservation notes](https://ocw.mit.edu/courses/1-060-engineering-mechanics-ii-spring-2006/pages/lecture-notes/)
and [Cambridge moving control volumes](https://www-mdp.eng.cam.ac.uk/web/library/enginfo/aerothermal_dvd_only/aero/fprops/cvanalysis/node31.html).
The formulas above are derived for this implementation; the sources do not
validate our cable constitutive law or code.

## Why ordinary endpoint power was insufficient

A stationary guide carrying a stretched cable at 2.2 m/s has zero guide-point
velocity, but the material is moving. In the toy example with 10 N tension,
traction power is 22 W, not zero. Replacing material velocity with guide
velocity loses that power. Adding the old reduced moving-length correction
on top of all the explicit transport terms would also double-count energy.

The tests independently differentiate the total energy integral of a uniformly
stretching cable over moving material limits. The moving-cut traction and flux
terms recover that derivative, including kinetic and strain-energy transport.

## The conservative transport substep

Uniform reference cells carry mass, three momentum components, strain-energy
inventory and kinetic-energy inventory. First-order upwind transport moves
all six extensive quantities with the same donor fraction. It supports either
flow direction, stops, periodic boundaries and explicit inflow reservoirs.
The returned net boundary transfer must be applied to the owning reservoir's
ledger; this primitive does not invent a finite reel or check its capacity.

This is a remapping/transport operator, not a self-contained cable PDE solver.
The transport speed is relative to the reference grid, not a separately chosen
physical cable velocity. Geometry, strain compatibility and force evolution
must be reconciled by the future coupled solver. Arbitrary admissible cell
inventories are useful conservation stress tests, not necessarily cable states.

### Numerical mixing is exposed

Mixing cells of different velocities preserves total kinetic inventory and
momentum, but the mean velocity resolves less kinetic energy:

```text
unresolved kinetic inventory = kinetic inventory - |momentum|² / (2 * mass)
```

This is numerical coarse-graining, **not rope damping or physical heat**.
It is tracked rather than deleted. For two equal masses moving at +1 and -1
m/s, half-cell mixing gives zero mean velocity but retains the missing 1 J
as unresolved inventory. This operator cannot be enabled in the mechanical
timeline until that defect is acceptably small or a better remap is used.

CFL is required to be at most one; invalid steps are rejected, not clamped.
Smooth-profile refinement is tested against an independent translated sine
profile. Exact one-cell shifts must reproduce the source states exactly.

## First guide coupling check

A stationary steady guide must balance traction **and momentum flux**.
The required contact force on the cable is outgoing momentum flux minus
the two cut tractions. The required contact power balances traction power
and kinetic/strain-energy outflow. These are required loads, not proof of
friction, wrap, retention, motor or brake feasibility.

For the 90-degree toy turn, reference speed 2 m/s, stretch 1.1, density
0.2 kg/reference-m and tension 10 N, momentum transport contributes 0.88 N.
Contact force on the cable is `(9.12, -9.12, 0) N`, not `(10, -10, 0) N`.
Guide reaction is opposite. Equal stretches give zero net contact power.
Unequal stretches additionally transport strain and kinetic energy.
Flow reversal leaves the inertial force contribution even in speed and flips
the contact power sign; both properties are tested.

## Verification and remaining gates

Nineteen focused tests cover analytic moving-domain energy, guide loads,
reversal, 1,000 randomized transfers, smooth refinement, exact shifts,
Galilean invariance of mixing, no-flow equivalence and invalid input rejection.
The campaign adds 10,000 consecutive random open-boundary steps and four
spatial resolutions with fixed acceptance thresholds. Results are saved in
`simulation/results/stage_12a3/transport/summary.json`.

All six campaign gates passed. The largest accumulated inventory-ledger
residual over 10,000 steps was 4.13e-13 in the corresponding SI component
units (mass, momentum or energy); each component was tested against 1e-9.
The finest smooth-profile integrated error was below 0.01 J. This does not
bound errors in a coupled elastic cable. The saved plot was visually checked.

Full regression: **725 tests passed**, exact test-ID coverage and unchanged
source manifest, in 318.1 seconds. Evidence is under
`simulation/results/stage_12a3/transport_verification/`. This checkpoint adds
19 tests without changing the previously sealed mechanical kernels.

![Transport refinement](../simulation/results/stage_12a3/transport/transport-convergence.png)

Before full payout coupling:

1. Reconstruct geometry/strain consistently during remap; account for elastic
   energy changes without turning numerical mixing into physical damping.
2. Add finite storage inventory and an actual changing-length active domain.
3. Couple force evolution and transport with independent timestep, mesh and
   splitting-order checks; recover fixed-material benchmarks at zero payout.
4. Add guide friction, termination compliance and rotor/drive dynamics, not
   merely the loads a hypothetical actuator would need to supply.
5. Reconcile endpoint half masses with material transport and body mass to
   avoid duplication, then repeat restart and integrated fault checks.

These are computer-work tasks. Measured properties will still be needed for
physical validation later. Passing this substep is not a substitute for them.

## Reproduction

```powershell
python -m unittest simulation.tests.test_stage12a3_transport -v
python simulation/scripts/run_stage12a3_transport.py
python simulation/scripts/run_parallel_regression.py --output simulation/results/stage_12a3/transport_verification --workers 4
```
