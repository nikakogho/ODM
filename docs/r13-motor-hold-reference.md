# Motor support and complete hybrid continuation

The complete continuation envelope now includes the event policy, source
hashes, solver controls, command schedule and all physical/hybrid state. A test
restores after an internal brake event and reproduces the next interval exactly;
rehashed invalid event tolerance is rejected.

A separate **preloaded**, brake-free motor-hold reference balances output
torque, motor torque, winding current and DC-bus current before advancing.
This is not a startup sequence or a recommendation to hold a person on motor
torque. It supports a 160 kg lumped load with provisional EA 2.5 MN, 1 m free
line and the equivalent annulus already described in the receiver report.

| Assumed gear ratio | Motor current magnitude | Battery current | Resistive loss |
|---|---:|---:|---:|
| 16:1 | 100.354 A | 34.625 A | 1611.35 W |
| 32:1 | 50.177 A | 8.191 A | 402.84 W |

These are calculations using the inherited 0.15 ohm motor and 0.01 ohm inverter
resistances. They are **not** measured Flipsky loss or continuous-current ratings.
The required output torque is about 109.52 N m. Doubling ratio halves current
and quarters assumed resistive loss at zero speed, while reducing available
output speed. The inherited mesh stiffness implies 1.095 rad preload: do not
mistake this provisional compliance for a verified gearbox specification.

Both ratios pass the 1 ms support and tolerance-refinement checks, with state
differences below 1.91e-12 and energy error below 2.33e-10 J. See
`work/r13-motor-hold-campaign-v1/summary.json`. The 360-test full experimental
regression passes with unchanged sources, no failures/errors/skips, in
184.310 s (`work/r13-motor-hold-regression-v1/summary.json`).

Electrical port-rating and power-loss topology checks are still needed. The
existing ideal motor-isolation resistor is not an unpowered inverter diode
model, and battery disconnection is not automatically motor isolation.
