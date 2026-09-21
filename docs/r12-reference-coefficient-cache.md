# R12 immutable reference-coefficient candidate

The exact-state controller reconstructed the same polynomial coefficients and
their derivatives on every evaluation, including every solver Jacobian probe.
Those coefficients depend only on the immutable control parameters, not on
time or physical state. A bounded 128-entry cache reuses them while preserving
the original arithmetic used to evaluate the reference at each time.

`work/r12-cached-reference-v1` passes two tests, including exact array equality
for 96 reference evaluations spanning randomized parameters and ramp boundaries.
Three alternating-order 2,000-call timing pairs take 0.81–1.13 s uncached versus
0.039–0.087 s cached. This is a **reference-evaluation microbenchmark**, not a
claim that the complete simulation becomes 13–21 times faster.

An explicit person-command adapter retains the existing force/current command
laws without changing original module globals. Whole-command parity and saved
trajectory parity are separate acceptance requirements before using it to claim
a simulation-level performance improvement. No mechanical equation, timestep,
tolerance, current bound or trajectory target is changed by the cache.

The whole-command test now passes exact dictionary equality for 56 randomized
states across startup, ramp boundaries and stopping times (14.37 s including
fixture initialization). It also confirms the original reference function was
not globally replaced. Saved-trajectory parity remains the next check.

The corrected 100 ms person-startup V2 campaign now passes exact saved-state
parity with the uncached V1 at 8/16 cells and both temporal tolerances. This
qualifies the candidate for that trajectory without a whole-simulation timing
claim; workload and concurrent-process differences confound elapsed comparisons.
