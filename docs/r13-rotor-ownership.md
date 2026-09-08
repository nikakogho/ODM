# R13.b rotor/carrier ownership equations

This is the implementation contract, not a passed integration claim.

Use the carrier frame, angular velocity `Omega`, locked inertia `I`, rotor
axes as columns of `A`, axial rotor inertias `J`, and relative speeds `w`.
The locked inertia includes each rotor's carried inertia once. Let `tau`
be axial torque on each rotor and `N` the total external moment on the
carrier-plus-rotor assembly. Internal motor/gear torque is not part of `N`.

```
H = I Omega + A diag(J) w
K = 0.5 Omega.T I Omega + Omega.T A diag(J) w
    + 0.5 w.T diag(J) w

I_effective = I - A diag(J) A.T
Omega_dot = inverse(I_effective) [N - Omega cross H - A tau]
w_dot = tau / J - A.T Omega_dot
```

`I_effective` must be positive definite. Rotor transverse inertia stays in
the carrier; subtracting all rotor inertia would be wrong. Fixed axes in
the carrier frame rotate with that carrier in world coordinates.

Independent identities required by tests:

```
I Omega_dot + A diag(J) w_dot + Omega cross H = N
dK/dt = N dot Omega + tau dot w
```

For two articulated segments, the joint constraint solve must use the
effective inverse inertia and the full gyro term. It is not enough to
change the unconstrained acceleration while leaving the old joint solve.
For contact impulses, use the corresponding generalized mass matrix;
the existing isolated three-rotor contact solve assumes a fixed carrier.

Electrical state owns the motor inductance/current and chemical/bus stores.
Mechanical generalized state owns that same motor's angle and velocity.
No independent second copy of motor inertia/energy may be advanced by the
electrical solver. Motor work uses relative rotor speed, while total external
mechanical work uses the physical carrier and rotor point velocities.

A preliminary 10,000-state randomized algebra check on this host found
maximum momentum-rate residual 3.83e-15 and power residual 9.77e-15.
Saved production tests and evolving-state checks are still required.
