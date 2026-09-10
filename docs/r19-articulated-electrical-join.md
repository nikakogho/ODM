# R19/R20 actual-current articulated join

The articulated-person/strap/chassis/cable model now shares RK stages with the
existing electrical port. Actual current drives the physical motor coordinate;
mesh torque drives the independent gearbox coordinate; static clutch/brake
constraints act on the drum. The resulting chassis motion changes the strap
forces and person motion within the same stage. There is no replayed load.

Six tests pass, including a causal comparison: changing the motor command
changes the person's motion, not only the electrical ledger. Other checks
cover energy and spatial momentum, exact simultaneous static locks, explicit
capacity failure, timestep refinement, electrical isolation/snubber heat,
invalid heat and duplicate rotor inertia.

Two implementation/test errors were caught before this result: NumPy scalar
circuit values were rejected by the strict state boundary (fixed by explicit
float serialization), and the isolation test initially read the battery-heat
index instead of the snubber-heat index (corrected against the port's declared
ledger ordering). No acceptance threshold was changed.

This remains a short coupled regression. Dynamic clutch/brake transitions,
launch/capture and body contact are not yet joined to this articulated branch.
The separate rotating lifecycle still uses a rigid person. Neither branch
is the finished whole-system simulation.

The source-frozen combined experimental regression now passes 116 tests,
without failures, skips or changed sources, in
`work/r19-articulated-drive-regression-v1` (65.88 seconds).
