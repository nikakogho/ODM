# R17/R19 articulated surface–plane contact

Each selected person segment can now carry explicit ellipsoid radii and one or
more stationary contact planes. The support point is recomputed from the full
3D orientation; its force acts through the articulated segment Jacobian, not
at the person's centre of mass. Contact is part of the actual-current and
hybrid articulated branch, with its stored energy and passive damping heat.

Six tests cover every-coordinate potential gradients, damping passivity,
separation/no adhesion, input/shape consistency, coupled timestep/energy
agreement and external wall force/moment versus total spatial momentum rate.

All quantities use SI units. `reporting_area` is an explicit input in m^2;
`reporting_pressure` is load divided by that declared area, in Pa. It is not
an emergent contact patch, tissue pressure distribution or injury/safety
estimate. Ellipsoid geometry is a provisional rigid surface, not measured
anatomy. Normal penalty contact does not yet provide tangential friction,
chassis collision, terrain meshes or swept collision guarantees.

Body/harness routing and load distribution remain open; this implementation
must not be mistaken for strap sliding/contact around the person.

The source-frozen combined regression passes 147 tests, with no failures,
skips or source changes (`work/r17-body-contact-regression-v1`, 73.56 s).
