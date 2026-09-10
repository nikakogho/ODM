# Two-line mechanical assembly proof

`scripts/twin_winding.py` is an unjoined mechanical prototype for R26. It maps
two winding/cable/rotor coordinate sets to the **same** equipment and person
coordinates. Each local contribution contains half the common dry-body mass
and inertia solely as an assembly device; summing gives one physical equipment
body and one physical person, not two copies of either.

Four focused tests pass:

- rigid-translation kinetic energy counts 160 kg of common dry bodies once,
  plus both ropes/projectiles;
- assembled equations agree with independent derivatives of the complete
  global mass and potential, including gravity;
- one relative motor torque reacts on the shared housing and affects the other
  rotor without creating external angular momentum;
- a short two-line dynamic case refines and accounts for ideal actuator work.

This is not two independent prescribed trajectories displayed together. It is
a shared mechanical solve. At that checkpoint the shared electrical and static
port joins below were not present. **Dynamic clutch/brake switching, capture
sequence, harness force ports and a full dual-line runtime remain open**.
The short ideal-actuator test is not the purchased motor model
and does not constitute a full R26 pass. It establishes the mass/state mapping
needed before those systems can be integrated.

## Shared battery/current enabling join

`scripts/two_drive_circuit.py` now joins both motor currents and gearbox mesh
coordinates to that shared mechanical solve. There is one bus voltage, one
chemical state, one battery-resistance heat ledger and one dump heat ledger.
Each drive retains its own inductive current and motor/ESC/snubber/mesh/output
losses. The battery current supplies the **sum** of both inverter currents.

Six focused tests pass: instantaneous power/current balance, asymmetric actual
current dynamics with energy/momentum, distinct shared BMS versus isolation,
inconsistent pack-input rejection, all BMS/isolation/dump power combinations,
and timestep refinement. The mechanical rotors are not duplicated by a separate
fixed-housing acceleration update.

This still leaves the drums disconnected from their gear outputs until a
clutch/brake join is implemented. No dual powered retrieval, capture or harness
qualification is claimed by the electrical component tests.

## Static clutch/brake extension

`scripts/twin_static_ports.py` now imposes each line's clutch and brake
constraints independently within the shared solve. The clutched gear phase
follows the integrated variable-radius drum angle; a braked material coordinate
does not creep. Capacity violations reject the static solution.

Three additional tests pass for mixed static modes with energy/momentum,
powered retrieval on one line while the other is held, and insufficient static
capacity. The initial tests exposed a tuple/array indexing error and an imported
test class that caused duplicate discovery; both were fixed. Nine distinct
electrical/static-port tests now pass. Dynamic slip/synchronization is not yet
joined to this twin reference, so the earlier single-line hybrid test results
must not be assumed to transfer automatically.
