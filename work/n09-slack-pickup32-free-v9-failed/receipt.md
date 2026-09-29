The first free-tangent integration attempt failed before trajectory integration.
`n09_transport.run` used `count` for both the coordinate count and the new
evaluation-budget callback. The initial output audit raised TypeError at
`physical(origin+z)[count:2*count]`. No trajectory or qualification was produced.
The focused regression independently caught the same error; its full log is
in `work/n09-free-tangent-regression-v9/tests.log`.

Fix: name the callback `count_evaluation`; preserve the numerical coordinate
count. Rerun both the source-frozen regression and the full case with fresh
output paths. This is an implementation error, not a physical-model failure.
