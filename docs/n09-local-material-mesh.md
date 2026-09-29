# N09 local material mesh integration contract

The common-runtime material partition is implemented for mass, kinetic and
potential energy, damping, air, fixed/body-owned guide ports, bending, local
held/free tangents, supported initialization and the independent vertical
reference. Qualification is active; this is not a route or mission pass.
The implicit uniform partition remains the default. This is needed to resolve a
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

## Implemented input and explicit exclusions

The optional N04 `cable.partition` object has `offsets_m`, `length_fractions`,
`minimum_length_m`, and `maximum_length_m`. It is included in configuration,
mechanical model identity and source-bound restarts. Omission preserves the
uniform model; invalid/folded partitions or out-of-domain states reject. The
compiled representation uses arrays so changing mesh size does not generate
a separate tuple-length type for every model. Sparse and independent dense
mass formulas consume the same declared knots, not an averaged cell length.

Nonuniform active self-contact **rejects** until its local measures and fixed
exclusion policy are implemented. Local-mesh DOP853 transport also rejects
until its stability envelope is qualified; implicit transport is available.
Neither exclusion is a passed contact/stability test. General RK4 step bounds
now use the smallest material cell instead of the mean cell length.

The first six equation checks passed. An expanded 62-test source-frozen run
retained one finite-difference instrumentation failure: a two-point 1e-7 m
probe of the larger contact energy differed by 6.18e-6 N against a 2e-6 N gate.
A fourth-order 2e-6 m probe reduces its maximum discrepancy to 1.62e-7 N;
the force gate is unchanged. The original failure is retained in
`work/n09-local-mesh-regression-v1`. The corrected V2 source-frozen run passes
all 62 tests, no skips, in 102.48 s including setup.

## Loaded static turn, limited result

`work/n09-guide-equilibrium-check-v3` solves a planar 90-degree spherical
contact turn with fixed outlet and hook, 8 m reference cable and approximately
1.6 kN tension. The local 0.25 m partition resolves the bend; four cells cover
the remaining straight span. This is an independent static-limit calculation,
not a new mission runtime. Its 8/16 and 16/32 local-cell comparisons **fail**
support/guide force gates. The 32/48 comparison passes: endpoint, outlet and
guide-vector differences are 1.255, 1.969 and 2.745 N. At 48 local cells,
16/32-point quadrature differs by at most 0.00709 N across those loads.

Every accepted equilibrium has internal force residual and complete external
load closure below 0.001 N. The initial V1 diagnostic had the wrong sign in
its *reported* load-closure sum and omitted that sum from its pass flag; it is
invalid as a balance witness and remains archived. The V2 correction and V3
campaign use the correct signed sum and require its gate. Three independent
tests check that sign, changed-boundary rejection and force-direction errors.
No source/force law was changed to make the coarse mesh comparisons pass.

The finest static penetration is about 0.331 mm with assumed contact stiffness
1e8 N/m^2. It is a penalty-model output, not measured compliance. Motion,
out-of-plane stability, physical retention and rolling inertia remain open.
