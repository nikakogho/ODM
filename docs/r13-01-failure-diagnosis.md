# R13.01 — fine-mesh failure reproduced and diagnosed

Status: complete for the retained endpoint-Coulomb benchmark failure. This does
not pass R13.02 or the full R13 integration seal.

The 128-element-per-turn run at 2.5 microseconds rejects step index 2170.
`r1301-exact-failure` reconstructs its physical state, prior impulse guess,
torque and timestep and reproduces the Newton line-search failure. The saved
failed iterate's residual reproduces exactly (maximum difference 0.0).

The linear system solves accurately: its maximum residual is 1.3569e-19.
The nonlinear residual norm is 2.1416e-6 m/s. Its largest component is a cable
momentum equation, but that alone does not identify the cause.

The directional check identifies contact edge 71: its projected trial impulse
length is 0.10178945805920157 and the friction-disk bound is
0.10178945805920182 in the solver's scaled coordinates. The iterate is within
floating-point rounding distance of the stick/slip boundary. The selected
sticking derivative proposes a correction directed into sliding. Along that
direction, the contact residual derivative differs by approximately 7.241e-5
from the Newton prediction, consistently over shrinking directional steps.
The residual increases rather than decreases. Changing the conservative finite
difference step over four orders of magnitude does not explain the discrepancy.

This is a nonsmooth branch-selection/globalization failure at a friction
boundary, not evidence that the hardware cannot work, nor an inaccurate linear
factorization. The existing cold-start retry can also land at this boundary.
The next substep will test a boundary-consistent generalized derivative while
leaving the physical projection equation and root acceptance tolerance intact.

Evidence: `r1301-direction`, `r1301-direction-v2`, `r1301-exact-failure`, and the
original `r13-certified-cold-retry-mesh128` report retaining full states and
failure witnesses. Latest pre-change full regression: 1,212 passes, no failures,
errors or skips, unchanged source files (`r13-cold-retry-main-full`).
