# Rotating winding-carrier reference: enabling substep

This independent implementation is under `experiments/`, not substituted into
the continuous fixture. It does not close R13, R19 or R20. It exists to resolve
the angular-momentum and body-offset terms that the translating fixture cannot
represent, and to provide a bounded reference for stiff integration.

## Physical coordinates and ownership

The state contains carrier position and a rotation-vector chart, deployed
reference length, all free cable node positions, and relative motor/gear
angles, with their generalized velocities. The rotation chart is explicitly
limited to norm below pi; it is not yet an unrestricted attitude runtime.

One kinetic-energy integral owns the dry carrier, wound rope, three axial
rotors, free rope and projectile. Wound mass decreases exactly as deployed
mass increases. Rope storage is a uniform annulus with transverse inertia;
it is not a modeled level-wind lay pattern. Editable drum-center and outlet
offsets determine point velocities and force moments.

Dry mass includes the hardware masses but excludes wound rope and projectile.
Dry inertia excludes the three explicitly modeled **axial** rotor inertias;
other hardware transverse inertia belongs in that dry tensor. This convention
must not be mixed with an input tensor that already contains those axial terms.

Material velocity in each moving cable element includes its mesh-transport
term. Exact linear-element kinetic quadrature supplies a common mass matrix.
The equations derive from that mass matrix and elastic/gravitational potential:

`M acceleration = force - grad(U) + grad(kinetic energy) - M_dot velocity`.

Consequently a motor's relative torque changes carrier rotation through the
same matrix. No fixed-housing acceleration trace is applied to a separately
advanced carrier. Total linear/angular momentum checks use the complete
carrier, stored/free rope and relative rotor contributions.

## Verification retained

`work/r13-variational-tests-v1`: **13 tests**, zero failures/errors/skips,
unchanged experimental sources. They include:

- positive mass matrix and constant inventory mass;
- independent Simpson integration of physical kinetic energy;
- complex-step derivatives checked against real finite differences;
- closed energy, linear momentum and angular momentum rates;
- world-rotation covariance, velocity boosts and exact gravity mass;
- internal motor torque/carrier reaction and offset force moment;
- rejected invalid states, implicit reversibility and resolved stiff response.

`work/r13-variational-rotation-v1` retains two short dynamic/refinement cases:
EA 6,000 N over 2 ms and EA 2.5 MN over 0.2 ms. Both pass the predeclared
1e-6 J energy, 1e-8 momentum/angular-momentum and 1e-6 coordinate-refinement
limits. These tiny reference intervals do not establish full-duty runtime.

The implicit-midpoint experiment uses
[SciPy's root solver](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.root.html)
and independently requires both successful termination and residual below
2e-9. It agrees with a resolved explicit short 2.5 MN case at a 20-times-larger
step in its test. There is no claim that midpoint conserves nonlinear energy
exactly or that this step size resolves every relevant force peak.

## Deliberate omissions / next join

The ideal drum-to-outlet guide span has no mass or detailed contact. There is
no brake/clutch switching, electrical circuit, launcher/receiver, self-contact,
jointed person, straps, body contact or thermal model in this new reference.
Those remain actual integration work. In particular, conservation of an
idealized model is not evidence that all physical terms have been included.

Next: stronger spatial/rotating transient checks and practical stiff runtime,
then verified generalized clutch/brake/electrical ports and the articulated
body/harness join. The parked detailed capstan solver is not being restarted.
