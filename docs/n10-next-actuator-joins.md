# Remaining actuator joins after the sealed-piston checkpoint

These are implementation tasks within N10, not replacement milestone IDs or
completed claims. The sealed common-runtime join and regulated supported
reference remain separately scoped until these joins pass.

## Bank ownership and the common runtime

Use the existing common electrical circuit as the sole battery/bus owner.
The independently tested air-bank state consists of one tank, one manifold,
regulator opening, four chamber/piston/export records and four finite valve
records. When joining it, remove the standalone test circuit; do not append
a second battery to the common runtime. Pilot power must draw from the actual
common bus and the same power must enter its heat ledger.

Each physical caliper needs a named inventoried component, piston mass,
component-local position and axis. Derive body-principal coordinates from the
actual current geometry; do not ask the user to recalculate them after a size
edit. Subtract the frozen piston contribution from that caliper's mass tensor
and add its actual moving contribution. Check realizable residual tensors and
component envelopes. An aggregate piston is not an adequate representation of
two separately located/failed calipers.

Only the active drive's two calipers contribute to its disc capacity. The
other drive's actuators still own their gas, valve power, mass and heat when
commanded; their torque must not be credited to the active disc. Preserve
independent jam, leakage and blocked-exhaust outcomes.

Join the same condensed mass and recovered piston accelerations to RHS,
friction-mode selection, exact sticking curvature and constraint impulses.
Extend restart/shape/unit/mass/energy tests and mirror the mounting geometry.
First qualify the supported finite-flow bank and the sealed moving bank;
open the free-flow domain only after the following transport decision.

## Gas motion and exhaust decision

Do not build a general CFD solver. Bound internal gas COM/inertia changes
against the declared body/load accuracy using current gas inventory, mounting
distances and the actual acceleration/angular-rate envelope. If the bound
fails, include the missing variable-mass/transport port. A gas-energy ledger
alone cannot justify omitted momentum or mechanical work.

Exhaust needs an explicit port or a demonstrated tighter bound. Opposed,
collinear exhaust outlets are a plausible custom-manufacturable design
comparator, not an installed solution: matched opposite momentum fluxes cancel
their nominal resultant, while imbalance and one blocked outlet do not.
Include finite manifold/backpressure where applicable; do not impose both
ambient pressure and a restrictive silencer at the same boundary. State
outlet positions, directions, flow coefficients, uncertainty and fault mode.

The broad three-cycle aligned-exhaust speed bound is 0.0692 m/s for the
provisional equipment plus a 120 kg person. A *specified*, not measured, 5%
net momentum imbalance would reduce it to 0.00346 m/s. The same fractional
imbalance gives 0.0110 m/s for equipment alone, which shows why a cancellation
claim cannot be transferred to every mission/body boundary. At 10% imbalance
the loaded bound is 0.00692 m/s. These arithmetic bounds neither choose an
acceptable error nor validate a manufactured nozzle pair. A blocked outlet
must retain the full residual jet, not the nominal cancellation.

## Protection, lifecycle and hardware feasibility

Join the finite-response relief with the finite valve/bus bank and run normal
cycles, varied fault onset/initial charge, regulator maximum-flow uncertainty,
relief stiction/undersizing, blocked exhaust, battery disconnection and depleted
supply. Test device outcomes independently of numerical convergence. Reuse
the retained bad cases as regression counterexamples, not normal missions.
The reusable `n10_relief_port` now matches the previous independent relief
reference exactly across nine pressure/fault combinations. It owns only an
opening state and exported mass/enthalpy, not another reservoir or battery.
Eleven focused port/reference/pressure-event tests pass in
`work/n10-relief-port-tests-v1`. The common-bank join itself is still pending;
these algebraic checks do not count as a coupled fault trajectory.

The output disconnect is still a separate physical gap: a catalogue tooth
clutch cannot substitute for a friction limiter. Retain the separate torque
limiter and braking paths, engagement alignment/speed permissives, finite coil
and spring return, loaded release uncertainty, both rotating-half inertias and
their mass/clearance consequences. Rebuild the affected package and launch
work before promoting any replacement. The 61.698 kg bare-clutch equipment
lower bound does not yet include a complete replacement air/protection package.

The endpoint is a coherent conditional drivetrain/actuator package and its
full common-runtime missions, not a growing collection of isolated witnesses.
