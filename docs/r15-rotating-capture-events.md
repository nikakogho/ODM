# Rotating reference: ideal receiver events

This enabling model targets an **engineered receiver**, not an arbitrary wall.
Crossing a specified plane inside a finite circular aperture enables a point
spring/damper at the crossing position. It starts with zero elastic energy and
preserves the projectile velocity. The damper then dissipates motion through the
ordinary shared-stage environmental heat ledger.

Crossing outside the aperture is a miss. Exceeding the provisional receiver
force capacity releases the spring and transfers its remaining elastic energy
to an explicit fracture-heat ledger. This all-to-heat fracture partition is a
declared approximation, not measured fracture dynamics. Rebound/contact/keeper
geometry and substrate failure are not modeled here.

Events are located by endpoint bracketing to at most 1e-10 s. This requires
resolved monotonic crossings within the short integration interval; no claim
is made that endpoint bracketing can discover arbitrarily fast hidden multiple
crossings. Event and timestep convergence remain required for each campaign.

Five focused tests passed: capture without state/energy reset, aperture miss,
weak-receiver release, timestep/event refinement, and finite isotropic damping
at coincident zero-preload attachment points. The combined suite is saved in
`work/r15-rotating-tests-v1`.

## Continuous investigation

`experiments/run_rotating_lifecycle.py` joins a compression-spring launcher,
free winding cable, separate 40 kg chassis / 120 kg person, provisional straps,
person support compliance, pre-contact governor, receiver and actual-current
drive. This is a bounded supported-person fixture with EA6000 N, no gravity,
and a 100 N target; it is not the full 16 m / 120 kg lifting duty.

The initial `work/r25-rotating-lifecycle-v1` run failed before any integration:
the adaptive timestep was a NumPy scalar, rejected by the strict numeric input
contract. This is a runner type-boundary error, not a physical failure.
