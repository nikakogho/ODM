# Contact/harness physical experiment — bounded design contract

User approved preparing the next physical experiment, 23 October 2026.
Deliver a reviewable unoccupied fixture, load schedule and measurement plan.
No fabrication, purchasing, contact with suppliers or physical operation is
part of this task. Preserve all earlier simulation receipts and failed gates.

## Decision to make

Select one explicit load path for the first static, low-clearance experiment.
Compare a chassis with two fixed roller rows against a person-surrogate with
a fixed foot contact. Solve person and equipment equilibrium separately with
tension-only straps and a compression-only back contact. Neither a rigid
person/chassis joint nor a controller-selected contact point is permitted.

This is a new, deliberately simple test fixture; it is not an E04 trajectory
or a copy of its inertia or controller. Equipment total is the prior 66.743 kg
load comparator, including fixture hardware, instrumentation and ballast.
The separate person surrogate totals 60–120 kg including its own hardware.

Coordinates use repository axes: X lateral, Y up, Z towards the wall. Wall
Z=0; initial person COM=(0,0,-0.45) m; equipment COM=(0,-0.10,-0.65) m.
Rope eyes=(+/-0.355,0,-0.57); fixed rig anchors=(+/-0.5525,1.50,-0.285).
These short lines have the same nominal directions as anchors at
(+/-0.75,3,0), but are a different fixture during movement.

Four actual strap branches connect person locations (+/-0.20,-0.30,-0.45)
and (+/-0.20,+0.30,-0.45) to equipment locations
(+/-0.20,+0.35,-0.65) and (+/-0.20,+0.65,-0.65), respectively.
A back contact at Y=0, Z=-0.55 transmits only a wallward normal in the model.
Two roller rows on the equipment touch the wall at Y=-0.20 and +0.55 m,
each with contacts at X=+/-0.40. Their reaction distribution is solved from
equilibrium; their locations do not move to satisfy a controller.

The feet comparator removes chassis rollers and puts the contact on the
person at Y=-0.75, Z=0, with rope eyes at Z=-0.45. Also give that alternative
the benefit of the analytically required adjustable pickup position. A
whole-body solution that requires a strap to push still fails.

## Prospective checks and stopping

- Fixed-geometry mass sweep: every integer mass 60–120 kg. This checks an
  algebraic model, not every real person's anatomy. Also derive affine load
  dependence so endpoint positivity can be assessed over the continuous interval.
- Roller sensitivity: all corners of person mass 60/120 kg, anchor height
  1.25/1.75 m, person COM Z=-0.45 +/-0.025 m and equipment COM
  Z=-0.65 +/-0.025 m (16 cases). All other mounting points remain fixed.
- Quasi-static positions at 0, 25, 50 mm rise, moving both bodies and their
  contacts together under fixed anchors. Not a dynamic or stability proof.
- Positive strap tension and contact compression; force/moment residues below
  1e-7 N / Nm; each roller row carries at least 10% of total wall normal for
  the declared roller envelope. Report the actual minimum.
- Independently reconstruct 3D force/moment balance from individual branch
  forces; test a deliberately impossible load path and a hand-solvable case.
- Report rig and local interface demands, measurement ranges and limits.
  Calculated service loads are not structural ratings or proof-test loads.
- No new time integrator, flexible-body simulation, motor tuning or attempted
  repair of the old 120 kg power-loss gate. If the fixture is algebraically
  feasible, the next missing evidence is its measured reactions, deformation,
  slip and parasitic support. Do not simulate those with invented material data.

Physical acceptance and stop limits will be stated in the handoff before any
physical data exist. Site structure, component installation, restraint/catch
capacity and execution remain for the test facility to verify against the
actual assembly. The deliverable is an experiment specification, not a
certified lifting appliance or a human-use design.
