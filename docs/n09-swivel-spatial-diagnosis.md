# Moving swivel spatial diagnosis

`work/n09-local-fine-candidate-v1` completes both 52-cell trajectories in
484.598 s including equivalence preparation and all comparisons. Only Newton
force probes were localized; full physical force, heat, material and response
remain unchanged. Three old/new full matrices agree to approximately 1.2e-15
relative norm. Warm Jacobian preparation is approximately five times faster.
The 52-cell temporal and heat gates pass; this fixes the retained timeout,
not spatial qualification.

Both spatial pairs still fail the unchanged 0.005 rad/s guide-yaw-rate gate:

| Mesh comparison | Maximum yaw-rate difference | Other declared engineering outputs |
| --- | ---: | --- |
| 16 to 28 cells | 0.043489 rad/s | Pass |
| 28 to 52 cells | 0.039895 rad/s | Pass |

The four straight-inlet cells remain unrefined. Nodal rates are separately
reported, not declared converged by passing body/load outputs. The exact
0.2 s continuation and static spatial passes remain scoped witnesses only.

## Diagnostic result, not a new solver

`work/n09-swivel-spatial-modes-v1` checks equilibrium conservative mass and
stiffness matrices at two derivative steps, without dropping any mode.
Reconstruction and derivative checks pass for all three meshes in 130.631 s.
The dominant yaw mode frequencies are 31.336, 31.348 and 31.370 Hz, with
approximately 97.5--98% initial yaw-rate participation. Linear conservative
20 ms yaw-rate mesh errors are 0.007318 and 0.004705 rad/s: materially smaller
than the nonlinear trajectory discrepancies. Consequently conservative mesh
dispersion alone is not a sufficient explanation of the failed motion result.

Next inspect nonlinear contact/friction quadrature and contact state at the
saved physical samples before another expensive mesh sweep. Do not change
friction, soften the guide, damp away motion or loosen acceptance solely to
obtain a pass. Neither this diagnostic nor the local Newton speedup closes N09.
