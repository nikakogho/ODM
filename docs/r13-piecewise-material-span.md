# R13.d — piecewise C1 material-span primitive

The new span representation supports multiple cubic Hermite elements with
shared position and material-tangent nodes. Internal labels interpolate the
moving endpoint material labels. Material velocity is the mesh's geometric
velocity minus material tangent times label transport rate; it is not simply
the nodal mesh velocity.

The primitive accepts global geometric Jacobians, so endpoint attachment and
body/guide motion can participate in the same mass matrix. Its mass and
tension-only elastic potential use the same material partition. Taut intervals
are resolved within each element rather than switching whole quadrature weights.

Three new tests establish:

- Exact single-cell recovery of the existing closed feed's geometry, geometric
  Jacobian, material-velocity map and tangent.
- Fixed-material-label finite differences for every coordinate of a three-cell
  moving-label span, and C1/material-velocity continuity at internal boundaries.
- Consistent mass and elastic-energy recovery when an existing cubic is
  represented with 2, 4 and 8 elements.

That last check verifies representation refinement, **not wave/peak-load mesh
convergence**. New independent nodal degrees of freedom still need to be owned
and evolved within the closed storage/guide/body system. This primitive alone
does not close the distributed-span gate or R13.

All 11 focused dependency tests pass with unchanged sources (3.45 seconds).
Evidence: `simulation/results/r13d-hermite-span/verification/`.
