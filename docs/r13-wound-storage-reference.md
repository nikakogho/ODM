# R13.d — finite wound-storage inertia and continuous material join

This work closes a **low-order reference system**, not the supported-body
runtime. The reference contains finite helical storage, feed, a finite circular
guide, active rope, an endpoint mass, a translating/rotating carrier and two
relative rotors. The electrical drive and articulated body are not connected
to it yet. R13 remains open.

## Winding geometry rather than a uniform ring

`r13_wound_geometry.py` computes exact partial-turn mass, center-of-mass
integrals and inertia tensors for a single-layer helix. Its kinetic matrix
includes carrier translation, carrier rotation, relative spool rotation and
their cross terms. It does not replace the stored rope by a centered ring.
The derivative with respect to stored length equals the mass and inertia of
the actual strand at the exit, checked independently by finite differences.

Five geometry tests compare the closed-form integrals with independent
256-point quadrature, check material arc length, test ten random full kinetic
energy integrals, reject overfill and handle empty inventory. The turn-clearance
test accounts for the helical minimum distance; merely choosing axial pitch
equal to rope diameter is slightly insufficient and is rejected.

The small example has a 30 mm core radius, 100 mm internal width, 5 mm rope
and 5.1 mm pitch. Its capacity is **3.805 m**, not 25 m. A purely geometric
100 mm core-radius, 210 mm width variant holds **25.888 m** in one layer, but
this is not a selected component or a cost/mass recommendation. It illustrates
the package-size tradeoff that R32 must assess. Multilayer winding and
crossovers cannot be inferred from this single-layer model.

## Closed material partition

The chain has three evolving material boundaries: storage/feed, feed/arc and
arc/active. Their intervals always sum to the same total material length.
Stored material contributes its full translated/rotated kinetic integral.
Feed, arc and active material use their own moving-material velocity fields.
The remaining rotor and carrier inertias are included once.

The storage exit is constrained to the actual helical material point. The
feed's end tangent matches the wound strand, while its other tangent matches
the arc. A test compares material velocities on both sides of each join;
it does not compare mesh-point velocities and mistake them for rope velocity.
Spool angle and stored length evolve dynamically: neither payout speed nor
spool speed is prescribed by the integration.

The exit constraint's force comes from the coupled mass matrix. Its numerical
work has a separate ledger and acceptance budget; it is not physical friction
heat. Tests independently check instantaneous energy/power, constraint
acceleration, linear/angular momentum and free fall. The preliminary evolving
test also checks actual material transfer and absence of duplicate inventory.

## Initial coupled evidence

The 2 ms campaign applies a relative storage-spool torque and evolves actual
material payout at 100, 50 and 25 microsecond timesteps. All ten declared
gates pass. The fine run releases 0.07893 mm of material from storage; energy
residuals stay below 1.6e-15 J, constraint work below 5.7e-20 J, position gap
below 3.4e-16 m and momentum errors below 4e-15. These tiny errors are from a
short smooth reference case, not a demanding peak-load qualification.

Twenty-eight focused dependency tests pass with unchanged source manifests.
Evidence: `simulation/results/r13d-storage/summary.json` and `verification/`.
The saved-state visualization was rendered and inspected. Frame calculations
are reused within quadrature evaluation without changing the physical model;
this is a local performance improvement, not a real-time runtime claim.

![Saved closed storage-chain states](../simulation/results/r13d-storage/storage-chain.png)

## Still missing before R13 can be sealed

- Spatial mesh refinement and comparison with the distributed-cable model.
- Tangential traction with the new [nonuniform arc material map](r13-arc-material-reference.md);
  representation of a tension gradient does not itself establish loaded holding.
- Physical storage/end-of-rope events instead of the current domain guard.
- Peel contact, level-wind actuation, winding friction, local clearances and
  load limits. The helix is a prescribed retained path, not a demonstration
  that loose rope winds into that shape by itself.
- Articulated-body, electrical, gearbox, clutch/brake/limiter and actual
  supported-scenario integration, followed by restart and full regression.

All coefficients remain provisional. The soft reference cable is not a
120 kg person lifting qualification, supplier specification or physical test.
