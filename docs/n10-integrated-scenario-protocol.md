# N10E integrated scenario protocol

This subdivides N10E; it does not introduce another roadmap or close N09.
The common supported fixture is a fixed housing and a 120 kg point load, not
the 175.21448 kg moving wearer/equipment assembly. Existing single-port tests
remain credited only at their own source revisions.

## Execution order and decisions

| Checkpoint | Physical experiment | Required decision and evidence |
|---|---|---|
| E.1b | Corrected nominal retrieval | Full 3 s trace; guarded stop and isolation; normal/refined common-time comparison; phase checkpoint load/continuation |
| E.1c | Nominal descent | Same plant, opposite travel, same gates and two tolerances; actual electrical energy direction, no assumed regeneration from speed alone |
| E.2a | Missing/slow brake release | Preload can pass while pads remain engaged; motion must be inhibited by actual release state, not elapsed time alone |
| E.2b | Exhaust blocked during transfer | Actual brake cannot recover; no isolation without demonstrated brake reaction/hold; motor support retained when available |
| E.2c | Inverter-control or pilot-power loss during motion | Preserve inductive current, bus, valve, gas and rotor state; passive bridge and finite brake return determine outcome; no success from an alarm flag |
| E.2d | Full battery, open dump, hot dump | BMS/dump switching and temperature act on the real sink; report terminal overvoltage or retained stop, not a silently clamped bus |
| E.2e | Worn/hot brake and controller mismatch | Frozen wear/temperature initial conditions and independent controller loss error; determine preload/release/stop/hold regions |
| E.3 | Repeated retrieve/descend and longer hold | Carry time, air, thermal stores, chemical energy and wear assumption across cycles; no reinitialization disguised as repeated duty |

Use the E.1 accuracy/energy gates for overlapping outputs. Fault outcomes
are **safe modeled stop**, **continued motor support**, **inhibited operation**,
or **failed support/domain limit**; successful numerical integration is a
separate field. No hardware safety claim follows from the first label.

### Bounded E.2c continuation probe

`scripts/n10_power_loss_probe.py` starts from the source-bound nominal
0.4 s motion checkpoint and continues to 1.3 s. At exactly 0.8 s it changes
only inverter-control and/or pneumatic-pilot power flags. It retains the
mechanical clutch, continuous current, pressure, valve opening, rotor/body
state and all accumulated stores/heat. Four declared cases distinguish control,
pilot loss, inverter loss and combined loss. Three focused tests check the
injection's exact state preservation and reject undeclared cases.

This first 600 s/case bounded experiment asks whether the existing component
joins can physically continue through loss during loaded motion, and records
brake slip, current and any terminal bus event. It is not a successful stop
criterion, long hold or a calibrated emergency-braking rating. The current
holding caliper's catalogue duty limitation remains. A completed diagnostic
must receive temporal comparison and a physical load/heat/outcome assessment
before broader fault qualification; a budget/domain failure is retained.
Subsequent extension cannot reset the state at 1.3 s or erase post-fault motion.

Every run records which actuator commands change, when, and whether an
initial condition differs. Failed release is injected before scheduled motion;
loss during motion uses the same initialized mission prefix. Faults never
rewrite trajectory history or delete stored energy. Fault injection is not
calibration and cannot justify changing a component rating.

## Prospective guard audit

The original E.1 driver checked actual preload reaction, material/body speed
at motor stop, and current/mesh torque before isolation. The guarded candidate
now additionally checks pad clearance at the motion boundary and independent
holding-brake reaction **before** motor unloading. These joins still require
the full source-frozen campaign; a unit test is not mission qualification.

Check the independent holding reaction **before unloading the motor**, not
only before its final electrical isolation. The counterfactual load-path
calculation opens the clutch without resetting current or mechanical state;
it requires an already stationary, sticking brake and 10% modeled torque
margin. This numerical screening margin is not a hardware safety factor.
Failure inhibits unloading. The later isolation guard additionally requires
current below 1 A and mesh torque below 1 Nm. Release requires positive
modeled clearance of at least 10 micrometres, zero brake capacity and the open
brake mode; it does not imply manufactured clearance has been measured.

The first declared fault cases are `no_release` (supply path blocked from
initialization), `slow_release` (0.5 s valve energization time constant) and
`blocked_exhaust` (exhaust blockage from the 1.8 s transfer request). The first
two must inhibit target movement and return to brake holding. The last must
retain motor support, not unload/isolate on schedule. Their `verified` field
means the declared modeled fault response was observed; `passed` remains the
separate nominal mission gate. An inhibited mission is never relabelled as a
successful retrieval.

The original 1,200 s/case review extension for cold refined qualification is
now explicit in the campaign runner. Both directions use fresh physical
states; only compiled code is shared to avoid repeated setup overhead.

The current clutch/disconnect uses commanded ideal capacity; actual
engagement/release dynamics remain a separate D.2 obligation. Moving-housing
gas/piston coupling, unequal caliper behavior and dynamic wear are also not
completed by this supported E suite. Select the required detail from the
chosen package and quantify uncertainty rather than inventing measurements.

## Investigation and runtime boundary

Nominal E.1 uses 600 s/case and 120 s/interval review budgets. A budget failure
is retained and triggers an explicit method review, not relaxed physics gates.
Warm compiled execution may be reused for a declared batch, with one-time
compilation and each case duration reported separately. Additional expensive
cases require a small falsifiable diagnostic first if the same numerical
failure has already occurred. Whole-device feasibility is the purpose; a new
generic solver or unbounded cable-tolerance campaign is not authorized by E.

Before N10 completion, resolve its remaining model joins and qualify the
actual provisional package. Before N13/N16, return to N09's failed dynamic
guide/slack cases. N18 cannot be claimed while either remains open.
