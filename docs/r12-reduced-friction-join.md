# R12 reduced friction solve joined to rotating lifecycle

The single-line hybrid solver now obtains its two-port mobility as
`G.T @ solve(M, G)`. Coulomb mode selection and fixed-mode feasibility are
solved in this two-dimensional port space. The actual constrained mechanical
advance is unchanged and retains every cable/body coordinate. This is an
exact Schur reduction for the fixed-normal clutch/brake model, not a reduced
physical cable or a diagonal-inertia approximation.

The original generalized-velocity roundoff scale is retained before reducing
relative velocities. A previous test exposed why using only already-cancelled
port velocities would falsely classify static contact as slip.

Full-coordinate and joined reduced selections agree for 1, 8 and 32 cells,
stationary/moving cases and four capacity combinations. Existing zero-slip,
capacity-event, simultaneous-port, heat, momentum, restart and timestep tests
also pass. The source-frozen regression in
`work/r12-reduced-port-regression-v1` passes 110 tests without exclusions.

This is an algorithmic join, not yet a measured end-to-end speedup claim.
Historical lifecycle results retain their previous source identities.
The four-cell adaptive lifecycle campaign starts from its initial state under
the new source version; it is not a relabeled continuation of an old result.
