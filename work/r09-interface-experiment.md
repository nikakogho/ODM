# R09 material-interface experiment — not promoted

This work proceeds outside the source-frozen electrical checkpoint. The files
in this directory are experiments, not an enabled replacement for the runtime.

The fixed reel outlet is the first ALE node. With paid reference length L,
cell width h=L/N, payout speed u and first-element tangent/stretch vector g,
its material velocity is u*g while its spatial position remains fixed.
An outlet reaction is solved together with reel acceleration, rather than
prescribing payout from a second simulation. The hook mass augments the last
node mass; it is not duplicated as another projectile state.

Writing J/r² as M, the effective reel acceleration mass is M+m0*(g·g),
where m0 is the outlet half-cell material mass. Reynolds transport contributes
the free-cut strain-energy density plus rho*u²*(g·g-1)/2 to the reel generalized
force. That term matches the free-side material-energy flux with the wound
side export; omitting it would only close the unstretched special case.
The free-rope and wound-rope masses always sum to rho*total_length.

The first experiment is a 0.02 s, 1% stretched straight strand with 0.1 m/s
initial payout and a 1 N hook load. At 2, 4, 8 and 16 cells, the maximum
energy discrepancies are respectively about 4.96e-9, 2.86e-9, 1.57e-9 and
8.27e-10 J. Halving dt from 10 to 5 microseconds changes none materially:
this is the first-order ALE spatial error, not a new physical heat term.
This small smooth test does not establish wave/launch/capture accuracy.

`r09_closed_reel_independent.py` eliminates the redundant constrained outlet
coordinates. Reconstruction occurs before evaluating a stage; it is not a
post-step velocity reset or an energy correction.

## Known issue before any promotion

The first prototype's derivative of the outlet tangent uses the payout
upwind branch. During retrieval the adjacent node uses the other donor,
so the bias acceleration must instead use that node's actual ALE position
derivative. Retrieval and spatial perturbations are therefore required
counterexamples. This initial experiment is retained to make that correction
auditable; **it is not a successful bidirectional interface checkpoint**.

Required next gates: payout/retrieval tangent derivative, independent momentum
and energy checks, nonuniform velocity and spatial rope cases, dt/mesh
refinement and runtime budgets, no projection/recreated states, finite
inventory guards, then join actual electrical/gear/clutch/brake states.
The closed spatial rope dynamics must still feed back onto a moving body and
harness before R13/R14/R25 can be closed.
