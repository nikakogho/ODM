# Capture arrest and distributed air: experimental checkpoint

This is a translating, orientation-constrained carrier fixture, not the final
articulated person/harness world. R14 and R17 remain open.

## Why the earlier sequence failed

The early capture controller allowed the reel to keep paying out after the
projectile reached its receiver. The extra line folded onto itself. Better
energy accounting did not make that geometry physically acceptable. The
failed soft/hard-contact investigations remain retained; no contact gate was
retroactively declared passed.

The revised candidate applies an independent drum brake 5 ms after capture,
ramps it over 5 ms, synchronizes the clutch, then releases it for controlled
retrieval. These are provisional control inputs, not qualified hardware
latencies. There is no velocity, mass, energy or electrical-state reset.

## Retained results before air

| Run under work/ | Duration | Maximum energy discrepancy | Outcome |
|---|---:|---:|---|
| r14-capture-arrest-10-v1 | 0.6 s | 0.00004394 J | No detected cable compression; short sequence only |
| r14-capture-arrest-50-v1 | 0.6 s | 0.00151034 J | Same short geometry result; larger brake not needed in this case |
| r14-capture-arrest-10-fast-v1 | 0.6 s | 0.00004212 J | Same bounded checks, **not** exact trajectory equivalence |
| r14-capture-arrest-10-long-v1 | 8 s | 0.00010343 J | No detected compression; quiet hold **not achieved** |

The long case uses the provisional axial viscosity 0.01. At its endpoint,
free-node RMS axial velocity is about 0.158 m/s and transverse velocity about
2.432 m/s. A quiet reel does not imply a quiet distributed cable. Increasing
axial damping alone would not directly address the dominant transverse mode.

The speed optimization also removed a nonidentity divide/multiply operation
from an exactly open clutch. The lossless short trajectory is sensitive to
that perturbation; see work/r14-zero-clutch-identity-note.md. We therefore do
not describe the runtime improvement as full-state-equivalent. An exact open
clutch identity regression and seeded direct-mobility comparison now exist.

## Aerodynamic model and evidence boundary

The new optional model applies quadratic drag to each segment's velocity
relative to specified wind. Normal area is diameter times actual segment
length; axial area uses cylindrical surface area. Four-point Gauss integration
uses linearly interpolated velocity and consistent endpoint shape weights.
Drag is coupled through the same carrier/reel mass matrix,
not applied after the mechanical step.

The force scale follows the [NASA drag equation](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/drag-equation/).
NASA also explains that the [drag coefficient depends on shape and flow conditions](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/drag-coefficient/).
The defaults (air density 1.225 kg/m3, normal coefficient 1.2, axial coefficient
0.01) are **provisional inputs**, not measured rope data or a Reynolds-number
qualified constitutive law. Coefficient sensitivity and mesh/time refinement
remain necessary before relying on this fixture's settling time.

The ledger explicitly separates fluid dissipation from wind work. Its discrete
identity is cable force power + fluid heat rate - wind work rate = 0.
Air heat is not mislabeled as cable viscosity or numerical dissipation.

The first midpoint implementation missed alternating-node motion entirely.
Its long run was intentionally aborted and retained as
work/r17-air-capture-long-v1. This is a failed coverage boundary of the first
62-test suite, not a successful aerodynamic settling result. Two new tests
cover this mode and refinement against analytic heat for velocity reversal.

The original five component tests cover analytic crossflow force, work/heat identity,
wind-frame transformation, coupled momentum/power, joined heat/restart, zero
drag and invalid states. The complete experimental suite now passes **62
tests**, with unchanged source hashes, in
work/r17-air-component-tests-v1. These are separate from the committed 1,408
production regression tests. Neither count is full-system validation.

After the quadrature repair, **64/64 experimental tests pass**, unchanged
source manifest, in work/r17-air-component-tests-v2. The air-on continuous
campaign is a separate pending gate.

## Unchanged acceptance and remaining work

Whole-run energy discrepancy must stay below 0.05 J. Time/mesh comparison
targets remain 2 N final tension, 2 mm payout/hook position and 0.1 ms capture
time. Quiet hold still requires tension within 100 +/- 2 N and reel/hook speed
below 0.01 m/s continuously for 0.1 s. No threshold is relaxed for this change.

Next: bounded air-on continuous run, sensitivity/refinement, complete
controller/input/restart contracts, spatial environment and rotating-body
coupling. The actual harness, full duty and empirical validation are not
delivered by this fixture.
