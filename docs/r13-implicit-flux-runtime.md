# Constrained implicit flux runtime investigation

Increment-law checkpoint: 339 experimental tests pass with unchanged sources,
zero failures/errors/skips, in 138.452 s. Report:
`work/r13-flux-increment-regression-v1/summary.json`.

The fixed-brake reference eliminates paid length and reel speed as algebraic
constraints. It is not an event integrator, moving-reel solver or launch model.

The first ordinary Radau trial failed its 50,000-call / 90-second budget at
tighter tolerance. A physical-scale finite-difference Jacobian reduced the
looser case from 30,997 RHS calls to 1,059, but tight Radau still failed. BDF
also failed the same declared budget, at 0.637 ms. All failures are retained.

The force law now optionally accepts an exact reference-plus-gradient-increment
pair. It uses the algebraically equivalent norm-difference identity to retain
changes smaller than one ULP of the pre-strained gradient. The internal face
gradient jump is also evaluated from the two parts. This is not force smoothing,
a changed constitutive law or an energy correction. Default callers retain the
old evaluation. Tests exercise sub-ULP axial strain, random 3D law/face parity
and inconsistent inputs.

After that change, both Radau tolerances complete: 1,185 / 2,768 RHS calls,
0.81 / 1.91 s wall time for a 1 ms reference. The complete state differs by
2.49e-11 between tolerances and by 9.10e-12 from the refined explicit result;
numerical-defect difference from explicit is 5.94e-18 J. V3 integrations
completed but summary serialization failed on a NumPy boolean; V4 is the
complete source-bound report. A separate 100 ms static run also passes both
tolerances, in 1.50 / 4.85 s. These are local timing observations, not guaranteed
full-system performance.

A 0.01 m/s disturbed case exposed another solver-interface issue: Radau's error
estimator evaluates an unaccepted trial with receiver heat -1.16e-15 J. The
strict physical validator correctly rejects that trial. It has not been relaxed.
The next repair is to separate non-feedback accumulated ledgers from the
physical nonlinear solve and integrate passive rates with positive-weight
quadrature, then validate accepted physical ledgers. No thermal-feedback state
may be omitted this way if such coupling is added later.

The positive-weight 3/5-point adaptive quadrature repair passes the 10 ms
disturbed case at both tolerances: state difference 1.60e-11 and absolute energy
residual 1.17e-10 J, in 4.49 / 13.10 s. The numerical defect is 2.13e-6 J and
is still not counted as physical heat. The 100 ms disturbed extension completes
at loose tolerance but hits the combined 50,000-call budget at tight tolerance;
that extension remains unpassed (`work/r13-implicit-supported-motion100ms-v1`).
The budget currently combines nonlinear integration and postprocessed ledger
quadrature. The next audit will distinguish those costs before choosing a
runtime remedy; it will not change trajectory or energy error limits.

The quadrature checkpoint passes all 344 experimental tests with unchanged
sources in 137.431 s. The independent two-endpoint consistent-mass rod reduction
also matches the completed loose 100 ms run within 2.52 nm position and
1.19e-7 m/s velocity (both endpoints). This is only a small axial low-frequency
sanity check; its passing result does not override the tight-run budget failure.
