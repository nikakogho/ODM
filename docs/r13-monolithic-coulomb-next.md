# Candidate next numerical method: monolithic dry-friction step

Status: derived implementation proposal, not implemented or accepted. It is
distinct from the old split conservative/Coulomb update, whose refinement
results failed. The immediate running comparisons remain the priority.

If regularized continuous integration cannot meet the accuracy/runtime gate,
the next useful hypothesis is to solve elastic motion and Coulomb impulses
simultaneously, rather than applying a friction kick around a conservative
step. This removes the artificial near-zero-speed friction time constant
without deleting the physical stick constraint.

For one fixed-carrier interval, use unknown end velocities and per-contact
tangential impulses. End positions follow trapezoidal kinematics. The existing
invariant discrete-gradient elastic/normal force supplies the conservative
part. For each midpoint contact, solve

`p = projection_to_tangent_disk(p - rho * v_relative_mid, mu * N_mid * h)`.

Here `rho` has effective-mass units, `p` is impulse, and the disk lies in the
local tangent plane. A converged interior disk solution enforces zero relative
tangent speed; a boundary solution opposes sliding. `rho` is a root-solver
scaling, not physical compliance or damping. The momentum equations must use
the same impulses, weights and rotor arms as this contact equation.

The discrete energy identity would be checked directly: conservative
discrete-gradient work cancels potential change, shaft/external work uses
midpoint velocities, and physical friction heat is `-sum(p dot v_relative_mid)`.
No root residual, constraint projection or timestep defect may be folded into
that heat. Midpoint pressure and geometry introduce temporal approximation
that still requires refinement; exact energy balance alone is insufficient.

Potential sparse layout: three velocity and three contact-impulse coordinates
per rope node, with an unused last contact constrained to zero and the rotor
speed as a border coordinate. Neighboring-edge dependence fits a local band.
The global rotor-reaction Jacobian row cannot be recovered by naive colored
finite differences: its individual entries require explicit derivatives or
separate perturbations. The earlier coloring failure must not be repeated.

Required precursor tests: isolated stick/slip and reversal against analytic
impulse solutions; energy and angular momentum; zero friction; fixed/free
endpoint limits; contact appearing/disappearing; target-law residuals; timestep
and spatial convergence; comparison against completed regularized cases as
epsilon shrinks; exact declared-clock restart. Only then attempt six-turn,
controlled-tail, realistic-stiffness operation. No claim of R13 closure follows
from this proposal.
