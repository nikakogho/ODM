# Consistent stick/slip derivatives

Status: experimental numerical correction inside R13; full qualification open.

The incremental-strain evaluation resolves the early mesh64 root failures,
but the mesh128, 5 us full pulse still encounters a line-search failure near
the stick/slip transition. This later failure is not assumed to have the same
cause as the earlier coordinate-rounding issue.

A separate defect exists in the mixed Jacobian: its impulse derivative uses
the current Coulomb-disk branch analytically, while a broad central velocity
perturbation can average both branches. Combining those blocks is not the
derivative of one consistent branch near the disk boundary. A targeted
one-sided test demonstrates the mismatch while the original all-column
finite-difference comparisons away from the boundary continue to pass.

Velocity/contact derivatives are now analytical too, including changing
closest-point weights, tangent plane, contact pressure and rotor arm. They
use the same selected projection branch as impulse and shaft-speed columns.
The conservative momentum block retains local centered differences; the
physical residual and root tolerance are unchanged. At a zero-radius contact
disk the projection derivative is zero, not a spurious sticking constraint.

Twenty focused tests pass with exact coverage and unchanged sources, including
the near-boundary directional test, dense-reference agreement, geometry and
Jacobian checks, early stiff-force steps and campaign import/replay checks.
The full mesh128 retry is next. Until it succeeds, this is a demonstrated
Jacobian-consistency fix, not a proved explanation of that whole-run failure.
