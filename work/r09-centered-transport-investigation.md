# Transport discretization diagnostic

The retained 0.5 s spatial/contact case still fails with first-order upwind
transport (1.679 J error). A centered momentum flux and centered geometry
gradient remove the same-state slack kinetic-energy residual, and reduce the
continuous no-contact spatial error from 1.837 J to 0.2504 J. The latter still
fails the unchanged 0.05 J gate; no adoption/acceptance is claimed.

The next bounded comparison addresses the elastic geometry-transport term.
For tension-only energy W(g)=EA/2 max(|g|-1,0)^2, elastic stress is
T=EA max(|g|-1,0) g/|g| and its conjugate potential is

    Psi(T) = |T| + |T|^2/(2 EA).

A discrete gradient between neighboring stresses is

    g_star = (T_left+T_right)/( |T_left|+|T_right| )
             + (T_left+T_right)/(2 EA)

when either stress is nonzero; use the mean geometric gradient when both are
zero. It satisfies (T_right-T_left) dot g_star = Psi_right-Psi_left.
Using this in the geometry advection makes the elastic transport power
telescope to the outlet energy boundary. It must be tested independently,
including mixed taut/slack and arbitrary spatial stress directions.

This is an alternative spatial discretization of the declared tension-only
model, not added physical damping. Energy consistency alone is insufficient:
test stability, geometry, angular momentum error/convergence, contact feature
events, full trajectories and runtime before adopting it. The exact physical
interpretation of compressed/slack elements and missing bending remains open.
