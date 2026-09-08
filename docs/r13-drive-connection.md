# R13.c — electrical/mechanical drive connection, ongoing

The electrical store now uses the motor rotor already owned by the
articulated mechanical state. There is no second electrical copy of motor
speed, angle or inertia. A constrained midpoint electrical operator couples
current, DC bus and battery to that rotor and the moving carrier.

The shared-clock world also evolves the compliant/backlash gear, separate
gear-output/intermediate/traction rotors, and clutch/limiter/brake contacts.
Motor and gear temperatures evolve from physical heat with an explicit
cooling ledger. Integer-clock snapshots preserve all of these states.

## Checks and fixes

- The generalized contact solver recovers the fixed-carrier R12 solver over
  200 randomized cases. Another 200 articulated cases check joint constraints,
  energy and split-interval equivalence. Ground braking now means torque into
  the actual moving carrier, not an unmodeled inertial ground.
- A projected zero contact speed needed a machine-scale dot-product tolerance.
  The initial strict-zero version failed the semigroup test; the corrected
  rule scales with floating-point precision and generalized velocity, not a
  tunable physical deadband. The failing test threshold was not relaxed.
- A fault-path electrical energy test initially exceeded its 1e-7 J gate by
  6.9e-9 J. Solving for small midpoint increments instead of subtracting large
  battery-charge coordinates corrected it, without changing the gate.
- A longer static holding probe exposed splitting-induced motion. Its original
  outputs remain in `holding-probe.json`: at 10 microseconds, the gear-output
  angle drifted 2.30e-7 rad and terminal speed was 3.77e-5 rad/s. Refinement
  reduced but did not eliminate this defect.
- Active static contacts are now included in electrical and mechanical
  subflows, subject to their torque capacities. The resolved probe has
  downstream angles below 8e-23 rad, speeds below 3e-34 rad/s and exactly zero
  contact heat. Opening the clutch correctly releases the gear-output rotor.

Saved evidence is under `simulation/results/r13c/`. The initial and resolved
campaigns are separate files. The resolved focused suite has **38 passing
tests**, zero failures/errors/skips, unchanged source hashes. Short slipping
and command-loss campaigns refine rotor speed differences by approximately
four when the timestep halves, preserve total momentum and satisfy a 1e-5 J
energy budget. Twenty full-state restarts across command changes are tested.

## Still required before R13 can be sealed

- Longer stop/engagement and overload cases; the present 1 ms slipping
  campaign is not an endurance or full-stop test.
- A load-disconnecting limiter's automatic mechanical trip/latch behavior:
  the current contact primitive is a friction limiter plus explicit opening
  command. Do not call it the final selected disconnecting cartridge yet.
- Traction rotor to actual moving material, finite storage/feed and every
  transported mass/momentum/energy term (R13.d).
- Actual supported-runtime geometry and support reactions, legacy-off and
  full fault/restart/numerical qualification (R13.e).
- Current/thermal supervisory control is not supplied by a raw PWM command;
  the modeled electrical fault paths must not be confused with that control.

This is a fixed-material coupling checkpoint, not a supported ascent,
physical parts qualification or authorization to build/use the system.
