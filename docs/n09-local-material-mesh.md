# N09 local material mesh integration contract

Implementation preparation, not an implemented capability or qualification.
The existing uniform moving-material equations remain the canonical runtime
until these joins and their tests are complete. This is needed to resolve a
small fairlead without imposing its element size on the entire 8–16 m span.

## One reference partition, used by every physical port

For deployed reference length L, mesh knots are zeta_i = a_i + b_i L.
The first knot is 0 and last is L. In element i, with local coordinate s:

- h_i = (a_(i+1)-a_i) + (b_(i+1)-b_i) L.
- h'_i = b_(i+1)-b_i.
- b(s) = (1-s)b_i + s b_(i+1).
- beta(s) = 1-b(s).
- Physical material velocity = mesh velocity + beta Ldot x_zeta.

Positive lengths must hold throughout a declared deployment domain, not only
at the initial state. `n09_mesh_contract.Partition` already tests that affine
endpoint condition. A local partition is not authorized to run below its
minimum deployment or beyond its maximum. Uniform a=0, b=i/N is the exact
existing limit. Model/config/restart identity must include the partition.

## Required equation joins

1. **Kinetic integral and mass matrix:** integrate each element with its h_i
   and beta(s). Update both the independent dense formula and sparse assembly.
   The complex-step kinetic gradient and Mdot must use the same geometry.
   The local position gradient retains its rho beta Ldot factor; cancellation
   of h_i against x_zeta does not remove beta's nonuniform dependence.
2. **Stretch/gravity:** use length/h_i, elastic energy per h_i and each
   element's own gravity moment. Differentiate reference measures with L.
   Wound mass and drum inertia still own total_length-L; no extra rope mass.
3. **Strain damping:** stretch rate is n dot (v_(i+1)-v_i)/h_i minus
   stretch * (h'_i/h_i) Ldot. Its material-coordinate force is the exact
   conjugate of that rate, and heat remains nonnegative under clipping.
4. **Air and guide friction:** replace uniform beta, not only segment length.
   Guide potential has L-force -sum(U_i h'_i/h_i). Moving-guide normal forces
   and friction also react on the owner body and its moment arm.
5. **Bending:** use a declared adjacent-element dual reference length and
   differentiate that length in the payout force. Retain the old equal-cell
   limit. Bending is provisional and needs a measured coefficient later.
6. **Self-contact:** the inherited uniform-length kernel cannot be passed one
   average h. Contact quadrature weights and their L derivatives are local.
   Reference-distance exclusions and closest-feature switches need an explicit
   validity policy. Unsupported active contact must reject, not disappear.
7. **Initialization:** place straight nodes using actual knots, not i/N.
   In the constant-stretch straight transport limit, nodal velocity from
   changing L is b_i Ldot times stretch, not (zeta_i/L) Ldot. Curved initial
   velocity fields must have their own stated meaning. Re-solve supported
   equilibrium with local element weights instead of interpolating an old pose.
8. **Numerics and input ownership:** explicit stability bounds use the smallest
   h_i; held-case tangents use local stiffness/damping; independent vertical
   mass-chain references use local consistent mass. The N04 input adapter and
   source-bound restart must reconstruct and verify the same partition.

## Verification before a route is credited

- Old uniform fixtures match the old equations within floating-point roundoff;
  old source-bound receipts remain historical, never rewritten as new passes.
- Dense and sparse mass matrices, the kinetic integral and compiled/reference
  acceleration agree for random nonuniform configurations and both payout signs.
- Finite differences/complex derivatives verify L-force, full potential
  gradients, passive power, total mass and frame covariance.
- Positive-definite mass and no collapsed/folded reference cells at domain ends.
- Independent straight transport and fixed-material limits; actual curved
  contact mesh/time/quadrature refinement; free-owner reaction and energy.
- Only then: a concrete guide route, its owned mass/inertia, launch drag,
  loaded retrieval force, bending sensitivity, clearance and full mission.

No spherical diagnostic or local-mesh test selects a real fairlead, justifies
a minimum bend radius, or proves the current package can contain the route.
Those choices must be reconciled with the provisional N03 package and remain
parameterized. Rolling pulleys require their own spin inertia and bearing
losses; a sliding spherical contact is not a substitute for those dynamics.
