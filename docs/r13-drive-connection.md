# R13.c — electrical/mechanical drive connection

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

## Extended stop and mechanical trip checks

The 30 ms friction-reference stop experiment now resolves an actual traction
rotor stop at 10.6 ms at all three timesteps. The other disconnected/slipping
rotors correctly retain motion. Peak energy residual is below 4.4e-8 J and
the final rotor-state changes refine. This is not a claim that every rotor
must stop together.

The design-default limiter now has an ideal mechanical threshold and latched
disconnect behavior. A friction-only limiter remains an explicit reference
option. The mechanical latch works without control power, survives commands
and restart, and does not transmit torque after release. It does not reset
just because an engage command is sent. The trigger is evaluated on the
physics clock with a recorded one-step timing bracket; finite detent travel,
release compliance and measured delay remain uncalibrated model details.

A time-varying overload trips at 4.000, 4.000 and 3.995 ms as the timestep
halves from 20 to 5 microseconds. Dissipation across the open limiter stays
exactly zero. The updated focused suite has **42 passing tests**.

An aggressive, unprotected 100% PWM case was also retained: the BMS opens
and the bus approaches zero at 7.06 ms, ending at the voltage-domain guard.
The limiter had already tripped and the traction brake remained held. This
is an explicit failed electrical operating case, not a successful operating
point. The 30% PWM overload experiment completes; it is not an optimized
controller. Current/undervoltage supervision remains required in R23–R24.

Evidence: `stop-probe.json`, `limiter-trip.json`, and `verification-trip/`.

## Still required before R13 can be sealed

- Detailed cartridge-specific transient validation; the ideal trip/latch is
  not a calibrated ball-detent geometry or a fabrication drawing.
- Traction rotor to actual moving material, finite storage/feed and every
  transported mass/momentum/energy term (R13.d).
- Actual supported-runtime geometry and support reactions, legacy-off and
  full fault/restart/numerical qualification (R13.e).
- Current/thermal supervisory control is not supplied by a raw PWM command;
  the modeled electrical fault paths must not be confused with that control.

This is a fixed-material coupling checkpoint, not a supported ascent,
physical parts qualification or authorization to build/use the system.
