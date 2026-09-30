# N09 supported off-axis guide screen

This check addresses a real pending dependency of free-body operation: whether
the finite grooved guide can sustain an outgoing line outside its nominal
plane. It uses the original 172.701 kg supported candidate, not the new
57.161 kg-equipment mount package. No old trajectory is re-labelled with
the heavier inventory.

The first driver attempt fails before simulation on a tuple/array setup
defect; it is retained at `work/n09-offaxis-equilibrium-v1/setup-failure.md`.

## Completed small-angle static branch

`work/n09-offaxis-equilibrium-v2` obtains full 3D force-balanced states at
0, +/-5, +/-10 and +/-20 degrees, in 107.14 s including warmup. Only the
outgoing line and finite receiver position change. Material, guide hardware,
strap rest lengths and disclosed carrier/person transverse/attitude supports
remain fixed. No cable-to-guide constraint is inserted.

All seven states pass the existing 0.001 N force and 1e-4 m/s² acceleration
initialization gates and require less than the configured 145 N m brake
capacity. Brake demand rises from 75.48 N m at zero angle to 80.40 N m at
20 degrees. Mirrored rope positions agree to about 1.2e-15 m or better.
This is a static algebraic branch, **not dynamic retention or stability**.

The contact audit is important: at 20 degrees, approximately 238 N of the
integrated scalar normal load lies on the **groove/rim corner**, out of
2991 N total integrated normal load. This scalar sum is not the vector
resultant or a rope tension. There is already a tiny corner contribution at
10 degrees. The model's maximum penalty penetration rises from 0.648 to
0.681 mm. Contact compliance is assumed, not a measured rope/sheave property.
Do not interpret this as a manufactured edge rating, wear life or retention
margin. Rounding of real corners and any swivel/keeper design remain inputs.

`work/n09-offaxis-audit-v1` incorrectly treats the nearest primitive's index
as a unique physical patch at a shared arc/rim endpoint. Floating-point ties
make mirrored corners appear as groove on one side and rim on the other.
V2 classifies the shared nearest-point footprint as a corner. The physical
normal, force law and trajectory do not change. Three focused tests check
corner symmetry, distinct surfaces, preserved normals and mirror rejection.

## Larger angles remain unresolved

The direct-from-zero initialization at +/-30, +/-45 and +/-60 degrees does
not converge in its bounded 30 Newton iterations. Force residuals are
192–1170 N, so those rows are **not equilibria or brake-demand evidence**.
Completing the diagnostic driver is not equivalent to all cases passing.
Receipt: `work/n09-offaxis-equilibrium-envelope-v1` (114.10 s).

A single bounded follow-up uses 5-degree static continuation from previously
converged equilibria, at the same hardware, equations and residual gates.
It tests whether the direct initial guess, rather than the physical branch,
caused the large-angle failure. Failed iterates are never used as accepted
predecessors. This does not simulate a manoeuvre or authorize removing body
supports. Mesh/contact-quadrature/stiffness sensitivity and dynamic off-axis
retention remain required before N09 qualification.

The continuation is complete as an investigation, **not as a passing angle
envelope**. `work/n09-offaxis-static-continuation-v1` converges through
25 degrees, then fails the line search at 30 degrees (156.36 N residual).
Higher requested angles are not attempted. The post-audit explicitly rejects
the incomplete requested-angle list, even though the original driver's
`completed` field only indicated normal program termination. The driver now
distinguishes these meanings; historical receipts are unchanged.

At the converged 25-degree state, brake demand is 83.39 N m. Integrated
scalar normal loads include 402.07 N at the groove/rim corner and 77.32 N
on the rim itself. This motivates guide architecture work, not a claim that
a real rope is retained. Total investigation runtime is 106.88 s.

## Real-hardware comparator, not a selected replacement

The [Petzl SPIN L1](https://www.petzl.com/US/en/Tactical/Pulleys/SPIN-L1)
manufacturer page, checked 30 September 2026, describes an integrated swivel
and protected rope path. It lists 290 g mass, 38 mm sheave diameter, 7–13 mm
rope range and 8 kN maximum working load. Thus a swivelling captive guide is
an existing manufactured mechanism, but this particular pulley is **not a
drop-in for the current 5 mm rope**. Its rating does not qualify our mounts,
dynamic loading or full assembly. Changing rope size changes storage, mass,
stiffness and bending assumptions and requires new simulations.

A custom swivel/keeper must have explicit geometry, angular inertia,
bearings, stops, friction and a load path. Silently rotating a massless guide
to follow the rope would conceal exactly the dynamics this screen exposes.
