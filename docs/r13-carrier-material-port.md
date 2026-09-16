# Rotating inventory and material-transfer port derivation

Status: four focused tests pass, including 30 seeded energy/linear/angular
momentum derivative checks, 20 independent closed-reference inventory comparisons
and translation-only recovery. This is an algebraic
carrier component, not yet a coupled free-cable trajectory or R13 completion.

## Conservation boundary

For a moving control volume, momentum and energy carried through its boundary
must be included separately from boundary force/work. The standard integral
laws are given in sections 3.2–3.4 of [Ain Sonin's MIT control-volume notes](https://ocw.mit.edu/courses/2-25-advanced-fluid-mechanics-fall-2013/d11fcb4ad68d875ce88a12c18c263932_MIT2_25F13_Fundam_Law-Son.pdf).
The following is this project's specialization and derivation, not a published
validation of this winch model.

Let `q` contain body translation/rotation, deployed material length `L`, and
relative motor/gear angles. Let `v = dq/dt`, `u = dL/dt`, `J` be the body outlet
point Jacobian, `g` the cable material gradient, `t` the outlet traction, `rho`
the mass per undeformed length, and `W` the cable elastic energy per undeformed
length. The material crossing velocity is `w = J v + u g`, not simply the outlet
velocity. Positive `rho u` denotes outflow from storage.

Using the existing annular-inventory kinetic energy, the carrier generalized
force contribution is

```
Q = J^T (t - rho u w)
Q_L += t . g - W + rho (|w|^2/2 - u w . g + gravity . outlet_position)
Q += explicitly specified relative-drive forces
```

Here the outlet geometry does not depend directly on `L`, so `J[:, L] = 0`.
The identity

```
v . Q = t . w - u W - rho u |w|^2/2
        + rho u gravity . outlet_position + drive_power
```

is the carrier-side boundary-energy balance. It is derived from the port
definitions, not computed from an observed energy residual to adjust a force.
The opposite flux belongs to the free cable. Signed `u` handles retrieval too.

The 9-by-9 carrier mass matrix includes dry-body inertia, offset stored mass,
annular rope axial/transverse inertia, relative drum speed `u/r(L)`, and motor
and gear relative angular speeds. Euler–Lagrange terms include mass-matrix
derivatives with respect to `L` and orientation. Relative-drive torques exchange
angular momentum with the housing through this matrix; a second ad hoc housing
torque must not be added.

## Checks and limits

`carrier_material_port.py` uses the existing variational model's dimensions,
rotation chart and annular assumptions. Its tests independently differentiate
actual stored energy and linear/angular momentum, including nonzero gravity,
offset drum/outlet positions, arbitrary orientation and signed material flow.
The constrained translational reduction reproduces the existing annular ALE
reel accelerations for payout, hold and retrieval.

Still required: coupled cable-field integration,
time/mesh/angular-momentum checks, actuator/current join, articulation/straps,
finite guide geometry and contact. The internal guide is still idealized; these
equations do not establish manufacturability, resolved wrap contact, cable bend
limits or winding-pack stability. No real material or hardware calibration is
implied by passing mathematical conservation identities.
