# Dry-contact refinement: passing executions are not yet a passing model

Current substep of R13; later R checkpoints remain open.

The 32- and 64-subdivision 20 us cases both complete the balanced 40 N,
10 ms pulse and exact midpoint replay. However, their spatial comparison
fails the 1% criterion: final angle differs by 2.4402%, final shaft speed by
2.3840%, friction work by 1.1699% and shaft work by 1.0724%. Comparing saved
tension histories, not merely their maxima, finds a 3.0425% difference.
The failure is therefore not just a near-zero final-angle normalization issue.

At 50 and 100 us, nonlinear root/line-search failures occur; incomplete
prefixes remain failed results even when their energy residuals are small.
The bounded 20 us cases take 105.66 s and 291.07 s forward for 32 and 64
subdivisions, respectively, under concurrent host load. This is not practical
whole-system runtime qualification.

The first 5 us, 32-subdivision run with the longer budget now completes and
replays exactly. Its final angle is 0.000147608117 rad, compared with
0.000145910914 rad at 10 us: approximately 1.15% difference, still above 1%.
The numerical kinetic loss decreases from 2.802 to 1.449 microjoules, while
friction work remains about 1.641 millijoules. Good energy behavior does not
remove the remaining motion error. Finer steps and meshes are still running.

The automated audit checks complete clocks, replay, finite values, physical
and numerical ledgers, root residual, source/fixture identity, duplicates,
metric peaks/finals and sampled histories. It requires separate time, space
and root-tolerance comparisons. Its first real-input invocation exposed a
Windows path-separator bug in source-manifest lookup. Normalization is now
tested, and duplicate aliases are rejected. The failed audit output is
retained alongside the corrected `r13-monolithic-coarse-audit-v2` output.
Six focused audit tests pass; the corrected audit still rejects the campaign
for numerical reasons, as it should.

This audit is deliberately limited to the fixed-carrier numerical experiment.
Even a future all-green result cannot close the moving-body, storage,
drivetrain, electrical, supported-wall and long-duration joins of R13.
