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
a shared mechanical solve. However, **there is no joined dual electrical bus,
clutch/brake switching, capture sequence, harness force port or full dual-line
runtime yet**. The short ideal-actuator test is not the purchased motor model
and does not constitute a full R26 pass. It establishes the mass/state mapping
needed before those systems can be integrated.
