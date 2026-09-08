# R13.d — closed spatial material reference, not an integration seal

This reference adds a freely translating and rotating finite-radius guide,
two moving material cuts and one relative rotor to the closed rope inventory.
It does **not** yet connect wound storage, the electrical drive, the articulated
supported body or the distributed cable mesh. Those remain required by R13.

## What is checked

The mass matrix is integrated from actual material velocity, including motion
relative to the mesh and the guide's rotation. Its coordinate derivatives
supply the convective inertia terms. Elastic and gravitational energies use
the same geometry and material partition. There is no residual-to-heat term.
The base carrier inertia excludes the explicitly modeled rotor's axial inertia;
an adapter to the earlier locked-inertia body convention must convert that
definition, not add the rotor twice.

The initial straight-span trial conserved energy and momentum, but that alone
was insufficient: it allowed different material velocities on the two sides
of a moving guide boundary. The current reference uses C1 Hermite outer spans,
matching the arc's position and material tangent. Independent finite differences
at fixed material labels check the velocity Jacobians, including both cuts.
This removes that interface discontinuity without an invented impact heat.

The guide's required normal reaction is computed from material acceleration,
tension curvature and gravity. A negative normal reaction raises an explicit
contact-loss error. A prescribed steady-flow test independently recovers the
centrifugal reduction in the circular-guide reaction. Free fall with slack
rope recovers gravity for the carrier and endpoints and zero normal reaction.

Other tests check rotation Jacobians, mass/potential derivatives, positive
inertia, instantaneous power, linear/angular momentum and evolving timestep
refinement. An initial finite-difference test itself had a denominator-sign
typo; correcting the test expression restored agreement with the independently
derived material Jacobian without relaxing the tolerance.

## Important limits

- The outer spans are low-order curved shapes, not a resolved flexible mesh.
  Quadrature refinement does not substitute for spatial-degree-of-freedom
  refinement. The guide's wrap and tangency locations are prescribed geometry.
- The contact-loss guard does not model detachment/recontact or prove that
  every other section clears the guide, obstacles or the body.
- The rotor has inertia and carrier reaction but no tangential traction port
  in this reference. There is no claim of capstan grip or useful lifting.
- The finite rotation chart rejects approaching its singularity; rebasing is
  still needed before unrestricted long rotations can be accepted.
- Wound storage, material exhaustion events, the existing body joint and the
  supported-runtime equivalence/restart seal remain open.

Evidence is in `simulation/results/r13d-spatial/`. The saved-state figure
shows the modeled geometry and the numerical energy residual, not animation
inferred from commanded motion.

The initial 1 ms campaign passes all six declared gates; 18 focused dependency
tests pass with unchanged sources. Energy residuals are below 3.9e-16 J and
velocity differences are below 5.2e-14 m/s. These are roundoff-level results,
so they **do not establish an observed convergence order** or a demanding
long-duration trajectory. Four-versus-sixteen-point quadrature changes the
final velocity by 5.7e-13 m/s in this near-straight case. Longer, more distorted
and faster-transfer cases are still needed. The recorded run times span
3.5–33 seconds per 1 ms trajectory under concurrent local workload: this
reference is not a practical full-system integrator yet.

## Stronger campaign: failed, retained

The 20 ms distorted/faster-transfer campaign is saved separately at
`simulation/results/r13d-spatial-stress/summary.json`. Energy and momentum
budgets pass, and a deliberately fast 10 m/s material-rate case correctly
raises contact loss. However, the timestep-refinement gate fails: final
velocity changes are 2.33e-8 then 1.11e-8 m/s, not the required reduction.
Eight-versus-sixteen-point quadrature changes velocity by **1.83e-4 m/s**,
above the 1e-6 m/s budget. This campaign is **not qualified**.

The fixed quadrature of a tension-only curved span can poorly resolve a
moving taut/slack boundary. The next correction will locate those boundaries
and integrate the taut portions explicitly; the failed evidence stays intact.
Passing global conservation alone does not settle that spatial-force error.

## Slack-boundary correction: stronger campaign passes

The corrected campaign is separate at
`simulation/results/r13d-spatial-stress-resolved/summary.json`. All original
seven gates pass without changing their budgets. Energy errors are 5.87e-9,
2.66e-10 and 7.90e-11 J. Final velocity differences reduce from 3.02e-8 to
9.37e-10 m/s. Eight-versus-sixteen-point quadrature changes the final velocity
by 8.9e-16 m/s. The same saved distorted state independently shows the old
fixed-quadrature acceleration changing with resolution, while resolved
8/16-point acceleration agrees to about 1e-13 m/s2.

The correction finds the quartic roots where the cubic span's material
tangent has unit length, then integrates only the taut intervals. First
derivatives include the correct moving-boundary behavior because elastic
energy vanishes at a taut/slack boundary; this does not justify arbitrary
higher derivatives through that boundary. Three dedicated tests check
known roots, exact polynomial energy and independent finite differences.

The high-speed failure is inadmissible already at its initial state. The
historical output field `last_valid_time: 0` is the starting timestamp, **not**
evidence that a physical interval was accepted before detachment. This is a
domain-rejection test, not a localized detachment/recontact simulation.

![Closed spatial reference](../simulation/results/r13d-spatial/spatial-reference.png)
