# Frozen initial continuous-fixture investigation

This joins the actual distributed rope, variable wound inventory, translating
carrier, motor current, compliant gear, clutch and independent brake to a
spring launcher, ideal on-axis receiver and compliant carrier restraint.

The carrier restraint is a real modeled spring/damper, not a prescribed body
trajectory. Its stiffness/damping are provisional fixture inputs. This is not
yet a person-lifting or articulated-harness case. The receiver's ideal latch
does not prove reliable attachment; off-axis capture is rejected, not silently
accepted. The spring launcher may recontact on return in this fixture.

Initial investigation: eight simulated seconds, 16 cells, EA 6000 N, 100 us
maximum step and 0.045 material CFL. After capture plus 50 ms, ramp clutch
capacity and request retrieval using a bounded provisional force/speed law.
Arm the brake only after 100 ms within 2 N of the 100 N target and below
0.01 m/s reel and hook speeds. Failure to reach this condition remains failure.

Initial run is diagnostic, not acceptance. Before accepting this substep:

- Compare genuine timestep/CFL halving, and material mesh refinement.
- Bound whole-world energy error below 0.05 J, final tension differences below
  2 N, paid/hook position differences below 2 mm, and capture timing below
  0.1 ms. These are fixture numerical gates, not safety tolerances.
- Run through a stable hold if eight seconds is insufficient; do not hide a
  failure by merely plotting a convenient early interval.
- Preserve restart including receiver latch, event time, heat and all drive/
  material states. Test negative receiver, weak brake and early isolation.
- Record practical runtime separately; use the ten-minute individual-case
  investigation budget. Do not inflate unknown hardware fidelity to justify
  unbounded computation before the joined model is usable.

The EA 6000 N fixture is much softer than the historical provisional 2.5 MN
HMPE input in parts.md. Neither is a measured material property. Passing this
fixture does not settle high-stiffness integration. A stiffness/runtime sweep
and justified integration strategy at the intended material envelope are still
required; this discrepancy must not disappear in a final scenario label.
