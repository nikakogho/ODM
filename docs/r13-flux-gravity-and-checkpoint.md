# Gravity and independent-rotor continuation boundaries

Checkpoint: 327 experimental tests passed with no failures, errors or skips,
unchanged source hashes, in 137.607 s. Report:
`work/r13-flux-gravity-regression-v1/summary.json`.

The ALE mechanical input now explicitly accepts a 3D gravity vector and two
external force ports (carrier and hook). Every stored/free material and endpoint
mass receives the same gravity field. The gravitational potential is evaluated
from the represented geometry, not omitted from the energy ledger.

The cell geometry and momentum discretizations need not have identical discrete
first moments. Their gravity-related power discrepancy is reported separately
as `gravity_geometry_defect_rate`, within the signed numerical energy defect.
It is not converted into physical heat and no force is adjusted to cancel it.
Supported-load qualification must bound this error under refinement.

Two focused tests verify that uniform free fall recovers the zero-gravity
relative dynamics, and that total momentum receives the complete system weight
plus the two external forces. A finite-difference potential/energy-rate check
uses wound storage in the latter test. These are not a held-person simulation.

The independent-rotor checkpoint retains both rotor velocities, Coulomb modes,
event history, physical heats, numerical defect and projection work. It rejects
rehashed history mismatch, a moving rotor labeled static, negative heat,
invalid energy reference and unsupported physical-validation labels. Its
wound-brake-event test restores the complete state and the next interval exactly.
The initial test mutated a Python tuple rather than JSON; that test-only error
was repaired by mutating the serialized representation.

The next receiver model is deliberately **pre-attached** and compliant. It
will be used to test supported load before adding launch/capture to this new
transport branch. It is not a replacement for the detailed receiver/contact
requirements or the existing reduced-model evidence.
