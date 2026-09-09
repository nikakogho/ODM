# Balanced-tail first complete reference: not a convergence seal

The 32-mesh constant-40-N-tail case in
`r13-balanced-tail-full-newton-long` completes ten 1 ms macro intervals and
replays the final five exactly from the retained midpoint state. The source
guard is unchanged. Its fixed carrier, 5 Nm sin-squared 10 ms torque pulse,
0.002 kg m² shaft inertia and provisional rope/contact parameters remain
distinct from the actual drivetrain and supported body.

- Relative tolerance: 1e-3; energy absolute scale: 1e-9 J.
- Forward runtime: 689.218 s; forward plus replay: 1,197.603 s.
- Final angle: 0.000149931436989543 rad.
- Final shaft speed: -0.161617138112911 rad/s.
- Every retained accepted state passes the declared physical energy gate.

Negative final speed is retained rather than removed by taking its absolute
value: the elastic rope can return energy while the driving pulse falls.
The tighter-tolerance and spatial comparisons have not yet passed. This run
does not establish a practical runtime or close R13. Earlier 180 s full-Newton
and 300 s standard-Radau failures are preserved beside it, not overwritten.
