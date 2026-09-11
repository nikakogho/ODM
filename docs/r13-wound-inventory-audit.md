# Finite wound mass: kinematic audit before rotating-body integration

The existing `simulation/src/odm_sim/r13_wound_geometry.py` already provides
exact first and second mass moments for a finite single-layer helix. It is
reused here; no new coil-geometry implementation is needed.

`scripts/wound_inventory_kinematics.py` checks the open-material inventory
identity for translating/rotating storage. If material leaves at rate `rho*u`
and position `x_exit`, the derivative of the stored first mass moment is

```
d(first mass moment)/dt = stored linear momentum - rho*u*x_exit
```

The exact finite helix includes a transverse first moment for a partial turn.
Spinning that partial turn contributes linear momentum. A circumferentially
averaged annulus removes this contribution; its equivalence is approximate,
not exact. The difference vanishes for a complete number of turns in the
stationary-carrier transverse-spin check.

The five focused tests cover 100 seeded arbitrary kinematic states, a partial
turn counterexample, a complete-turn limit, independent numerical
differentiation of the exact mass moments and finite-capacity rejection.
This establishes an inventory identity, **not** a cable/body force solver.

The finding does not establish that the annulus approximation is too inaccurate
for the design. Its omitted momentum and moment must be quantified over the
intended operating envelope and either retained or bounded against declared
trajectory/load tolerances. It should not become an indefinite requirement to
resolve every winding detail irrespective of its effect.

For a stationary carrier and a constant-speed single-layer winding, the
transverse first-moment magnitude is bounded by `2*rho*a*R`, where `a` is
arclength per radian and `R` is the cable centreline radius. The omitted spin
momentum is consequently bounded by `2*rho*a*R*abs(omega)`. This is an analytic
bound for this geometry, not a bound for multilayer crossovers or a guarantee
on full supported-body trajectory error.

Remaining integration work is explicit: map the material exit into a finite
guide/outlet, pass equal-and-opposite mass/momentum/angular-momentum/energy
transport to the body and reel, then repeat body-motion and mesh-refinement
checks. Single-layer capacity and axial traverse cannot be silently replaced
by the compact equivalent-annulus geometry used in the current translating
reference.
