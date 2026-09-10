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

The 1200-second-budget repeat completed in 864.70 wall seconds, with maximum
energy error 3.73694e-8 J. The original-tolerance and tighter 3-second endpoints
pass the unchanged comparison: maximum generalized-coordinate difference
6.86293e-6, maximum generalized-rate difference 2.82044e-5, capture-time
difference 1.24932e-8 s. Evidence is in
`work/r25-adaptive-continuation-comparison-v1/tolerance.json`.
Neither run reached quiet hold. Numerical tolerance agreement is now evidence
for the bounded trajectory, not evidence that the controller meets its task.

After these runs finished, review found that the adaptive topology comparison
did not distinguish a miss from a capture when both had crossed the receiver
plane. It now includes anchor presence, with a regression where identical
coordinates but different attachment states must be rejected. Historical
results retain their historical source hashes; they are not silently relabeled
as results from the repaired version.

## Rotation representation

`scripts/rotation_charts.py` is a separately tested coordinate-change utility:
it preserves orientation and physical angular velocity, including rigid-body
energy and articulated attachment positions/velocities. Four tests pass.
It is not yet enabled in the lifecycle. The adaptive comparison currently
uses coordinate differences; a chart change must not be mistaken for a
physical error. The present rotation-range guard therefore remains active.
