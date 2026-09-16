# Directional flux: independent endpoint comparison

The candidate now has a fixed-material endpoint-mass join using shared
gradient/momentum face fluxes and the existing tensile boundary impedance.
It changes numerical dissipation only; it does not change the cable law or
claim a moving outlet, guide, gravity, motor or supported-body integration.

The matched 50 ms comparison against the existing nodal cable discretization
passes the existing endpoint/angular/energy budgets at 128 cells. No limits
were relaxed from the older fixed-material cross-discretization screen.

| Cells | Endpoint position difference | Endpoint speed difference | Flux angular-momentum error |
|---|---:|---:|---:|
| 32 | 4.350 micrometres | 0.680 mm/s | 5.82e-6 kg m2/s |
| 64 | 3.075 micrometres | 0.480 mm/s | 2.18e-6 kg m2/s |
| 128 | 2.043 micrometres | 0.301 mm/s | 8.40e-7 kg m2/s |

The finest angular error passes 1e-6; the coarser errors do not. Angular
momentum is not exact in this finite-volume representation. Linear momentum,
geometric closure and energy including explicitly labeled numerical loss
remain near roundoff. The nodal comparison uses a different time integrator
(DOP853 versus Radau), and its own energy/angular checks also pass.

Thirteen focused tests pass, including 50 seeded external-force power and
momentum checks, axial recovery and an independently perturbed sparse-Jacobian
dependency check. Evidence: `work/r13-impedance-endpoint-v1/`.

This is the soft EA100 N, zero-gravity fixed-material reference. It is not
full-stiffness or hardware evidence. The separate finite-amplitude slack
spatial gate has failed on both 32/64/128 and 64/128/256 grids and remains
open pending the next qualified range. The endpoint pass does not erase it.
No parent R09–R13 gate is closed by this checkpoint.
