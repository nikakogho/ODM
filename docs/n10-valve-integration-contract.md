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

No moving-housing qualification is added. Actual regulator, tank, valves,
plumbing and mounting must replace the unspecified release-supply inventory
before N15 feasibility. Neither a zero mass/cost assumption nor an unlimited
external air supply is permitted. Wear, electrical energy-limit faults and
service-stop duty remain separate N10 obligations.
