# N10D.2d valve lag and pilot power contract

This next join answers two concrete questions: does finite valve response alter
brake reapplication, and does release require energy from an actual finite bus?
It is not a calibrated valve or detailed electromagnetic-spool model.

Use an explicitly provisional pair: normally closed supply and normally open
exhaust, both mechanically returned. Common release control energizes supply
opening and exhaust closing. The two area fractions have first-order response;
loss of control power commands mechanical return rather than instant venting.
The existing stuck-supply/blocked-exhaust faults override the physical flow
areas. They do not provide an extra air source. Two identical calipers still
share one aggregate chamber representation and one finite tank in this bench.

Provisional inputs: 5 ms energization and 10 ms return time constants, 2 W total
coil load, 90% regulator efficiency, partial drive between 20 and 24 V actual
bus voltage. These are sensitivity inputs. A catalogue switching time must not
be relabelled as a first-order time constant. No particular commercial valve
is selected or its pressure/flow/voltage/response rating claimed satisfied.

The common electrical RHS must remove the exact pilot input current P/V from
the actual bus. Its matching cumulative heat owner enters the global ledger
once, independently of the nine drivetrain thermal stores. This reduced model
neglects stored magnetic/spool energy and treats pilot input as heat; it cannot
predict detailed coil temperature or spool reaction. Fractions, heat and fault
commands persist across restart. Electrical isolation of the motor is NOT loss
of valve command power; the two controls remain explicit. A finite isolated
bus must discharge if release remains requested.

Acceptance: analytic exponential response; zero/partial/full drive and mechanical
return; finite-capacitor energy balance and undervoltage; common-RHS power
closure and no double-counted heat; exact restart; actual differences in gas
flow/capacity under lag and faults; reduced stiff-interval refinement. Repeat
continuous supported normal and fault traces after the join. Preserve the
instantaneous-valve path when the new option is absent.
The paired traces retain dense-v1 gates and add 0.01 V bus, 1e-4 J pilot heat
and 1e-5 valve-fraction comparison limits, declared before the valve campaign.

No moving-housing qualification is added. Actual regulator, tank, valves,
plumbing and mounting must replace the unspecified release-supply inventory
before N15 feasibility. Neither a zero mass/cost assumption nor an unlimited
external air supply is permitted. Wear, electrical energy-limit faults and
service-stop duty remain separate N10 obligations.

## Joined checkpoint

The optional `valves` model now owns supply/exhaust area fractions and cumulative
pilot heat in the common state. Its actual load enters the same bus derivative;
the heat is accounted once and independently quadrature-checked. It survives
strict source-bound restart and can be entered through the configuration input.
The instantaneous path stays available only when the option is absent.

`work/n10-valve-join-tests-v1`: 72 passing selected tests, no failures/errors/
skips, unchanged sources, 207.643 s including compiled legacy-path checks.
Normal and blocked-exhaust continuous cases each pass paired dense-v1 refinement,
with unchanged force, energy and event limits plus the declared valve/bus gates.
Normal/refined runtimes are 168.298/240.104 s; blocked/refined 136.405/193.309 s.

The normal case now restores contact near 0.079048 s and first recaptures the
drum at 0.081250 s, but releases again at 0.106340 s and finally recaptures at
0.115137 s. This extra slip episode is retained. Final payout is 11.2258 mm;
brake heat is 4.47634 J. The payload still oscillates (final -0.22072 m/s).
With blocked exhaust it descends 440.08 mm and is still falling at 2.92887 m/s
at 0.35 s, with zero available brake torque. Numerical acceptance is not an
engineering safe-stop pass.

Both cases consume 0.133333 J pilot energy during the 60 ms powered interval.
The isolated 0.01 F bus falls from 50 V to 49.732618 V, matching capacitor
energy loss rather than an unlimited auxiliary source. The normal pair differs
by less than 6.35 ns in event time, 6.97e-8 m/s in payload speed and 7.54e-8 in
valve fraction. The blocked pair differs by less than 4.25e-7 m/s in payload
speed. These are reduced-model numerical findings, not measured actuator data.
