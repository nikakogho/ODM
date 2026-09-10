# Rotating continuation runtime review

The 1e-8 error-controlled fixture completed its exact-state continuation from
1 to 3 seconds in 575.37 wall seconds. Its maximum accounted-energy error was
1.23517e-7 J, but it did not achieve quiet hold. This is not a successful
operational cycle.

The 1e-9 comparison reached the original 600-second budget before 3 seconds.
`work/r25-adaptive-tight-continuation-v1` retains that failure. It is not a
completed-horizon comparison and cannot be presented as one.

For this bounded comparison only, the budget was increased to 1200 seconds.
Accuracy tolerances, controller period, physical parameters, comparison limits
and original energy reference were not changed. The exact 1-second state was
reloaded, and complete, content-hashed checkpoints are now emitted every
0.25 simulated seconds. A budget failure now retains a complete state too.

The cost is justified to distinguish accumulated integration error from the
physical/control failure to settle. It does not establish practical full-duty
runtime. Further long campaigns require a measured runtime strategy, not
repeated unbounded extensions.

## Rotation representation

`scripts/rotation_charts.py` is a separately tested coordinate-change utility:
it preserves orientation and physical angular velocity, including rigid-body
energy and articulated attachment positions/velocities. Four tests pass.
It is not yet enabled in the lifecycle. The adaptive comparison currently
uses coordinate differences; a chart change must not be mistaken for a
physical error. The present rotation-range guard therefore remains active.
