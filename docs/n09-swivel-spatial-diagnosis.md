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

The saved-state contact quadrature diagnosis now completes
(`work/n09-swivel-contact-quadrature-v1`). On the 52-cell trajectory, 16-to-32
quadrature changes total yaw torque by at most 9.57e-5 Nm and elastic yaw
torque by 1.32e-6 Nm. This is evidence about those saved states, not a proof
that reintegrated trajectories agree. Together with the modal result it
justifies one actual higher-spatial-resolution probe before changing methods.

The first 100-cell launch is rejected by the old admitted input size, before
any physical evolution. An explicit extension now admits up to 256 cells and
64/128 local contact cells. Nine focused old/new tests pass. Reuse of the
52-cell comparison prefix is allowed only through a pinned source verifier:
the three relevant files must differ from `1f05d4bc` by the exact named input-
bound edits, with all physical equations otherwise unchanged. Arbitrary stale
sources are rejected. `work/n09-swivel-next-mesh-v2` is the new 100-cell
temporal/spatial probe; its 300 s interval and 1800 s total budgets are explicit
cost allowances, not changed accuracy or physical acceptance thresholds.

The v2 attempt failed during first-interval heat quadrature after 300.02 s,
with no accepted physical interval. V3 moves cold compilation outside the
interval budget (but inside the total 1800 s budget), without advancing state.
It completes the normal 100-cell 20 ms trajectory. The tighter 1e-8 run then
fails its 300 s first-interval budget at internal trial time 2.332 ms; no tight
interval is accepted. Total v3 runtime is 862.13 s with unchanged sources.
Therefore no 52-to-100 spatial pass, or even 100-cell time-refinement pass, is
claimed. The retained `energy_passed` field for the unfinished tight trajectory
is vacuous at its initial state and must be read with `completed=false`.

Further blind mesh growth is not justified by this result. The next cable
investigation must target the nonlinear contact/friction error or improve the
same-equation response cost with independent equivalence checks. N10's owned
moving-actuator join proceeds independently; N09 is still required before N13.

## Reviewed tight 100-cell result

The saved normal 52/100 yaw-rate discrepancy drops to 0.006305 rad/s, giving
a concrete reason to finish its time check. The tight-only recovery therefore
allows 750 s per interval and 1800 s total, reusing the complete normal trace.
It first compares the disabled optional moving-piston path against the old
`ef4369bc` electrical/hybrid implementation: full RHS is bitwise identical at
three actual disturbed poses, and the mode mass/mobility/acceleration agrees.
Other reused physical sources remain pinned; no active actuator is introduced.

`work/n09-swivel-tight-recovery-v1` completes in 794.46 s with unchanged
sources. The 100-cell time pair passes all declared outputs, heat/energy and
internal node/rate time checks. Maximum yaw-rate time difference is 4.63e-6
rad/s. The 52-to-100 spatial comparison **still fails** at 0.006306 rad/s
against 0.005. All other declared engineering spatial outputs pass, including
0.327 N guide-force and 0.0134 N receiver-force differences. Internal node-rate
spatial discrepancy remains 0.0536 m/s, reported separately and not passed.

This is improved evidence, not N09 completion. The next refinement must be
cost-reviewed using the now-measured work and aimed at deciding the remaining
spatial discrepancy. No wider yaw tolerance or invented numerical damping is
authorized by the proximity of this result to the gate.
