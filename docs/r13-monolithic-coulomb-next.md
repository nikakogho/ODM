# Candidate next numerical method: monolithic dry-friction step

Historical proposal; the bare midpoint variant below was rejected. The later
endpoint prototype is implemented experimentally: see
[current reference status](r13-monolithic-endpoint-reference.md). Neither is
an accepted supported runtime. The original proposal follows. It is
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

## Pre-implementation objection: midpoint stopping can be wrong

The bare midpoint contact equation above is not sufficient. For an isolated
rotor with positive initial speed and enough Coulomb impulse to stop it, an
interior-disk midpoint solution can enforce zero *average* speed by returning
the negative initial speed at the endpoint. That preserves kinetic energy and
reports zero midpoint friction heat, yet is the wrong stopping trajectory.
Consequently, exact work balance does not qualify this proposed method.

Before implementation is promoted, it needs either localized slip-to-stick
events with a consistent post-event constraint solve, or a different contact
time discretization with an independently justified dissipation/error split.
An endpoint-velocity projection cannot simply be substituted while retaining
the midpoint heat formula: its physical and numerical work require a fresh
derivation. The isolated stopping/no-spurious-reversal test is therefore a
blocking precursor, not an optional stress case to add after a capstan demo.

## Literature boundary and next prototype

Acary's study treats nonsmooth elastodynamics with unilateral contact and
separates algorithmic energy/dissipation from mechanical work. Its Moreau–Jean
formulation uses endpoint contact velocities alongside a theta-method for
smooth terms; it is not the bare midpoint friction rule proposed above.
This supports investigating an impulse/endpoint formulation, but does not
supply a proof for our nonlinear rope, moving friction geometry or capstan
thermal ledger. [Primary research report, sections 4–5](https://arxiv.org/html/1410.2499).

The next bounded prototype will therefore start with backward-Euler endpoint
kinematics, a monolithic Coulomb impulse equation, and the existing conservative
discrete gradient. Its kinetic algorithmic loss is explicitly
`0.5 sum(m |v_new-v_old|²) + 0.5 J (omega_new-omega_old)²`.
That term must remain numerical loss, never physical friction heat. Physical
friction work uses endpoint relative velocity in this first-order scheme.
Both that work approximation and all trajectory/force errors require step
refinement. Angular-momentum consistency with moving contact geometry needs
its own check; no theorem for a linear fixed-geometry system is transferred
to this nonlinear case by assertion.
