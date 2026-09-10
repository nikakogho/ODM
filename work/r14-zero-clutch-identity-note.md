# Open-clutch identity correction and non-identical trace

The zero-capacity clutch path was optimized to be an exact identity on the
mechanical velocities. Previously the adapter converted u to u/r and back to
r*(u/r), even with zero torque/coupling. That round trip can change the last
floating-point bit and also perturb the coupled carrier velocity.

The new 0.6 s lossless capture/arrest trace is NOT bitwise identical to the old
one. The largest internal nodal velocity difference is about 5.20 m/s, while
paid length differs by 0.0000429 m and hook position by about 0.000161 m in x
and 0.000110 m in y. Electrical-state differences also exist. Both energy
errors are below 0.00005 J, but this does not make the entire state equivalent.

Thus the runtime change must not be sold as a fully trajectory-equivalent
optimization. The exact open-clutch identity is physically required; retain
the old trace as a roundoff/sensitivity counterexample and add an exact
zero-coupling identity regression. Lossless internal cable modes remain
sensitive, so compare refined/regularized physical cases before making
predictive claims about those internal velocities.

These changes were applied together; the full-trajectory comparison does not
by itself isolate the identity correction as the sole source of every later
difference. The round-trip mechanism is directly inspectable, while its
trajectory amplification needs that explicit distinction.

Other optimizations reject impossible contact using a monotone projected-gap
proof and skip exactly zero contact augmentation. They do not change contact
coefficients or hide active contact. Their geometry invariants are separately
tested. The new long run uses the predeclared 0.01 Ns provisional viscosity;
it must not be confused with the lossless equivalence comparison.
