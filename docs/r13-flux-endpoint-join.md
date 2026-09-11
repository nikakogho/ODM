# Fixed-material endpoint join for the flux candidate

This is an intermediate component, not an adopted full rope/body solver.
It gives a fixed reference-length spatial cable two freely translating endpoint
masses. Both masses receive the opposite cable force on the same ODE clock.
Boundary traction is radial and nonnegative; a closing endpoint cannot receive
a spurious compression push from an unconstrained vector impedance.

The interior Rusanov loss and boundary impedance loss are accumulated as a
**numerical energy defect**, not physical heat. Summed cable material gradient
remains equal to endpoint separation. Linear momentum is conserved in the
absence of external forces. No payout, gravity, rotor, body rotation, harness
or contact is present in this component.

Five focused tests cover semidiscrete energy/momentum/geometric balances over
20 seeded states, no-force slack translation, endpoint recoil, independent
time-tolerance agreement, Galilean covariance and no compression at closing
endpoints. The initial geometric balance finite-difference test missed its
bound at 2.22e-10 because it subtracted nearly equal metre-scale coordinates.
The exact derivative of this linear invariant now passes the stricter 2e-12
bound; no dynamics or physical acceptance limit was altered for that repair.

## Retained evidence and an important failure

The 50 ms 8/16/32/64-cell recoil campaign passes its declared energy, linear
momentum and geometry checks. However, reconstructed spatial angular momentum
is **not exactly conserved**. Its error falls from 2.57e-4 to 3.25e-5 kg m²/s.
These are not hidden inside the energy ledger.

A separate comparison reuses the existing R10 nodal cable with both actual
endpoint masses, no transport, no viscosity and the same continuous initial
shape/velocity fields. The original 16/32/64/128-cell comparison **fails** its
1e-6 kg m²/s angular bound: 128 cells gives 1.066e-5. Its finest endpoint
position and velocity differences do pass their original 2e-5 m and 0.002 m/s
bounds. The nodal reference preserves angular momentum below 5e-18 and energy
below 2e-15 J in this campaign. A finer doubling sequence is being checked;
the failed result remains in `work/r13-flux-nodal-endpoint-v1`.

The 128/256/512 follow-up now passes all original finest-grid limits, without
widening them. At 512 cells endpoint position differs by 4.893e-6 m, velocity
by 2.565e-4 m/s, and angular momentum by 4.448e-7 kg m²/s. The paired 512-cell
integrations take 87.63 s in this short soft-cable check. This is evidence for
this bounded refinement case, not a practical stiff full-lifecycle benchmark.
`work/r13-flux-nodal-endpoint-fine-v1` retains all three grids and source hashes.
The current endpoint component is included in the 303-test source-frozen
experimental regression (`work/r13-flux-endpoint-regression-v1`).

The saved-results figure was visually inspected; crowded log-axis labels in
v1 were repaired in v2. It exposes limitations rather than depicting a finished
machine: `work/r12-flux-limits-visual-v2/limits.png`.

Even a passing fine fixed-material result cannot close moving-outlet mass,
momentum, energy and geometry transport, or establish full-weight dynamics.
