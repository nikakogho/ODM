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

## E.2d prospective sink-stress profile

The qualified 0.1 m / 1 s nominal descent is a poor sink stress: its actual
receipt consumes 379.845 J chemical energy, dissipates 455.313 J motor heat
and 30.335 J ESC heat, and generates zero dump heat. Sampled battery current
ranges from -0.002246 to +5.99491 A (positive discharge). Therefore changing
only the dump switch in that run would not test sustained regenerated power.
These figures belong to `work/n10-guarded-service-campaign-v2/descend`.

Prospective replacement stress profile: same supported 120 kg fixture and
initial paid length, 0.4 m descent over 1.5 s using the same quintic reference;
peak commanded line speed 0.5 m/s. Retain 0.2 s release, 0.4 s motion start,
0.4 s settling allowance, 0.2 s brake-return check interval, 0.3 s unloading
and 0.7 s isolated hold. Total 3.5 s. Actual guards, not these scheduled times,
authorize motion, unloading and isolation. The larger motion must pass a
healthy nominal run before using its fault outcomes as joined evidence.

`scripts/n10_service_schedule.py` makes timing explicit and uses an absolute
cycle epoch without resetting physical state. The new
`scripts/run_n10_sink_service.py` joins this schedule to the existing plant,
stiff intervals, physical event transitions and actual-state guards.
The default schedule reproduces the old controller over 301 clocks and all
release/unload permission combinations. Derivative, peak-speed, continuity,
epoch-translation and invalid-duration tests also pass.

`scripts/n10_regen_scenario_screen.py` uses actual provisional circuit/gear
coefficients in an independent constant-radius steady-lowering balance. Its
24 points cover 120/175.21448 kg, three radii and four speeds. This selects a
test, not a validated trajectory. The 175 kg points are separate whole-mass
bounds, not a hidden change to the supported fixture. Traverse, compliance,
acceleration, thermal feedback and battery dynamics are omitted explicitly.
Four checks cover lossless power, complete included loss partition, direction
change and invalid domains. Receipts: `work/n10-regen-scenario-screen-v1`
and `work/n10-sink-scenario-tools-tests-v1` (eight tests, no skips).

After the healthy profile, run full initial battery with healthy dump, open
dump, and initially hot/tripped dump. Full battery is an initial operating
condition, not a discontinuous mid-run OCV reset. Hot-dump stored energy must
be included in the initial ledger, not injected without work accounting.
Keep actual BMS, bus, thermal and brake events. No bus clamp, current reset,
automatic safe-stop assertion or invented controller fault response. Compare
terminal events as well as completed trajectories at both tolerances; an
overvoltage terminal is a retained model-domain failure, never a pass.

The first hot-initial-condition test caught an incorrect expectation that the
common generated-heat ledger already contained initial thermal energy. That
ledger deliberately excludes the constant initial offset to avoid double
counting its thermal partition. The sink driver now records the 42,750 J
initial offset and physical initial total separately, adds the constant once
to physical totals, and leaves the inner restart energy reference in its
original generated-heat convention. Cooling or subsequently generated heat
is not added twice. The failed v1 test receipt is retained. Short real hot-state
integration, all initial-condition restarts and no-false-completion checks are
part of the tool tests; full trajectories still need their own evidence.

### Retained first faster-descent result

`work/n10-sink-healthy-v1` stops at the guarded 2.3 s motor-stop check, not at
the requested 3.5 s endpoint. It takes 379.955 s including compilation, with
unchanged sources. Position error is +2.827 mm, paid speed -0.01575 m/s and
payload speed -0.01732 m/s; the latter two fail the 0.01 m/s gate. Brake vent
is inhibited. Peak observed paid speed is 0.51351 m/s (above the 0.5 m/s
command peak); peak actual current 42.8728 A; maximum sampled energy residual
3.96e-9 J. This is a retained controller/timing failure, not numerical failure
or a qualified descent. The run does regenerate, reaching sampled battery
charging current 6.86649 A, although the whole prefix still consumes 84.99 J.

Before another full run, `scripts/n10_sink_settle_probe.py` continues the exact
source-bound failure state with powered position hold and the brake released.
No time, current, pressure, cable state or heat is reset. It asks when all
actual 10 ms observations over 0.2 s meet the original position/speed gates.
Two checks reject a quiet endpoint preceded by motion, missing clocks, gaps
and nonfinite values. A new settling allowance will be based on this bounded
suffix, then rechecked from a fresh initial state. This is not permission to
relax stop limits or apply the holding caliper while moving.

The exact-state suffix now finds the first clean 200 ms sampled stop window
at 2.630 s, with no reset or physical parameter change; wall time 155.756 s
including fresh compilation. Receipt: `work/n10-sink-settle-probe-v1`.
The revised prospective profile retains the same 0.4 m / 1.5 s movement and
all old speed/position limits but allows 0.9 s settling, checking transfer at
2.8 s and ending at 4.0 s. `n10_stop_window.py` additionally requires every
10 ms observation over the preceding 0.2 s to satisfy those limits. This is
a sampled persistence gate, not a claimed continuous supremum bound.
The failed 0.4 s settling allowance remains in the v1 receipt; the longer
profile must still pass a complete fresh initial-state run and refinement.

The fresh healthy run now completes all 4.0 s and passes every declared
single-run gate, including the 200 ms sampled stop window, independent holding,
unloading and isolation. Receipt: `work/n10-sink-healthy-v2`; elapsed 524.102 s
including cold compilation, unchanged sources. Final paid travel is
0.400133395 m. Whole-cycle chemical energy consumption is 299.676 J and dump
heat is zero; the intermediate regenerative interval remains the sink test.
This is not yet a temporal comparison or a full-battery pass.

`run_n10_sink_campaign.py` requires that passing, current-source baseline,
runs its refined counterpart first, then pairs full battery, open dump and
hot dump. Seven new runs plus the explicitly reused baseline are planned.
A numerical agreement on terminal overvoltage is recorded as a domain-failure
counterexample, not a successful mission. Ordinary incomplete/failed cases
stop the campaign for diagnosis. Seven campaign/comparison tool checks pass
in `work/n10-sink-campaign-tools-tests-v1`; the physical campaign is ongoing.

The healthy isolated tail additionally passes a fresh-process restart:
`work/n10-sink-healthy-restart-v1`, 138.485 s including compilation. Seventy
actual intervals from 3.30 to 4.00 s reproduce the uninterrupted final state
exactly, with maximum interval energy residual 1.17e-10 J and unchanged
sources. This is a complete isolated-tail check, not a full-mission replay
from every phase. Two tool checks preserve hot initial stores and reject
missing progress, energy failure and unexpected terminal events.

## E.2e prospective robustness cases

Reuse the now-paired healthy 0.4 m / 4.0 s service sequence and all its gates.
`run_n10_conditioned_service.py` changes only explicitly declared initial
wear/heat or the controller's loss estimate. Its separate process-local
wrapper is source-fingerprinted and restored after the run; it does not alter
the frozen nominal driver or introduce another physics solver. Every checkpoint
records the variant and its controller parameters. Generic nominal restart
tools must not silently substitute their controller for these variants.

First screen initial independent brake holding for six cases: 6.096 mm wear,
7.620 mm wear, half/fifth thermal capacity, no loss compensation, and twice
the nominal loss estimate. Wear changes the force-matched local plant before
initialization, not during motion. Hot conditions carry their initial stored
energy; fade temperatures remain provisional examples, not allowable PFS duty.
An inadmissible loaded initial hold is a rejected condition, not a successfully
inhibited mission: the fixture already contains a suspended load.

Then run admissible cases from fresh physical states, prioritizing 6.096 mm
wear and no loss compensation. Complete each at normal/refined tolerance
before interpreting differences. Half-capacity heat and doubled compensation
follow. Declare 1,200 s per case and review after each normal failure before
spending on its refinement; initial screens are not substitutes for trajectories.
Reusing compilation within a batch is allowed, resetting physical state between
different **initial-condition experiments** is explicit, and is not repeated
duty. E.3 still requires continuous state across successive cycles.

The paired healthy stress profile now agrees over all 401 common samples:
paid length within 1.57e-11 m, current within 7.76e-7 A and events within
2.33e-10 s. Refined wall time is 766.355 s including cold compilation.
Full-battery and dump cases are still running; this statement credits only
`work/n10-sink-campaign-v1/healthy-refined` and `healthy-comparison`.

The first robustness tool receipt (`work/n10-conditioned-tools-tests-v1`)
has four passing assertions but **fails its source-freeze gate**: a separate
comparison module was added while the broad source snapshot was running.
It is retained as an unsealed test run, not counted as a passing checkpoint.
The new frozen rerun includes the comparison/campaign checks and correct
mode labels for inadmissible initial states.

The frozen v2 tool receipt passes six tests with unchanged sources, 104.296 s
including compilation. It checks original-driver restoration on exceptions,
nested-wrapper rejection, physically unchanged plants for controller-only
errors, hot-energy ownership, worn initialization, and refusal to compare
different controller estimates even when the physical plant is identical.
The declared physical robustness campaign is now running; tool passes alone
do not credit those service cases.

### Retained worn-brake transfer failure

`work/n10-conditioned-campaign-v1/worn_6mm` completes 4 s numerically but
fails nominal holding/isolation: the 6.096 mm wear plant has 84.167 N m
pressure-free capacity, yet still has **zero** pad capacity at the fixed
3.0 s transfer check. Its larger released travel and weaker return spring
delay closure. Capacity rises to 76.798 N m by 3.15 s and 84.167 N m by the
endpoint. Motor support is retained throughout; no brake-only hold is claimed.
Case wall time 451.169 s; campaign 553.738 s including initial screens, all
sources unchanged. The campaign stops here; its other full cases did not run.

The controller checks holding only once. The corrective candidate will poll
the same actual holding guard, timestamp successful authorization, start the
entire 0.3 s unloading ramp from that timestamp, and require the full 0.7 s
isolated hold afterward. It must not authorize a late transfer with an already
elapsed ramp. `n10_transfer_timing.py` declares a one-second extra deadline;
a brake still unavailable within that window remains a failed nominal mission
with motor support retained when available. This is exact-state sequencing,
not a measured fault detector or qualified worn-caliper response.

The 7.620 mm wear and fifth-capacity thermal initial states cannot hold the
loaded fixture at all (41.258 and 51.160 N m). They remain rejected initial
conditions; changing transfer timing cannot repair that capacity deficit.

## E.3 first continuous-cycle join (prepared)

`continue_n10_service_cycle.py` loads an actual completed, passing isolated
endpoint. It verifies the source manifest, exact parent-final match, common
energy reference and absence of latched power faults. No automatic BMS or
inverter recovery is performed. The holding/reaction/current/mesh checks and
a conservative 0.001 rad/s relative clutch-speed screen must allow re-engagement.
That speed is a prospective numerical guard, not a catalogue response guarantee.

Only the ideal isolation command changes at the join. Cable position, rotor
motion, current, pressure, temperature, chemical energy, accumulated heat and
absolute time remain unchanged. The existing physical mode selector handles
any residual clutch slip; no velocity projection or energy deletion is added.
The same fixed-housing plant and interval solver then execute the next 0.4 m
movement, reversing direction from the healthy descent, with the same 1.5 s
profile, 0.9 s settling allowance and actual guards. Each completed cycle can
supply the next source-bound checkpoint.

Initial scope is the exact 4.0-to-8.0 s continuation, then a return descent
if accepted. It is not a many-cycle endurance result. Declare 1,800 s/case
for the continuation, justified by the measured 524/766 s fresh normal/refined
single-cycle runs plus new join/event cost; retain the 120 s interval review
and unchanged energy/accuracy gates. A short actual re-engagement check must
pass before the full continuation. Paired continuation and cross-cycle
inventory/thermal/air summaries are required before crediting E.3.

Two retained short-join test attempts clarify zero-time events. V1 incorrectly
requires a complete uninterrupted 2 ms interval; V2 handles the detected
clutch-zero-slip event but still incorrectly requires its zero-duration mode
change to advance the clock. V3 instead requires an actual changed mode and
limits any same-clock chain to four events, retaining the existing physical
event handler and its explicitly accounted projection work. It does not allow
an unchanged zero-time state to loop indefinitely. Full cycle runs await that
source-frozen short-join check.

V3 now passes nine checks with unchanged sources in 124.769 s, including
the actual 4.000-to-4.002 s continuation. The initial same-clock event changes
clutch mode from slipping to sticking with zero reported join energy error;
the subsequent physical interval completes. The delayed-transfer timing
helper's tests also pass, but it is not yet integrated into a physical run.

The retained worn-transfer figure is
`work/n10-worn-transfer-figure-v2/worn-transfer.png`, rendered and inspected.
It shows saved capacity and motor current only, not a predicted corrected
trajectory. V1's annotation crossed the curve; V2 relocates it.

### Full-battery nominal result (refinement pending)

The first full-battery / healthy-dump service completes all 4 s and all its
single-run gates in 863.698 s, unchanged sources. Dump heat is 269.785 J and
chemical energy consumption is 566.802 J. The actual switched dump therefore
works in this reduced mission, while consuming additional battery energy with
the inherited 59 V / 58 V hysteresis band. The approximately 270 J dump result
must not be inferred from a healthy 50 V case that never switches the dump.
Its tighter run is ongoing; no paired full-battery claim is made yet.

### Full-battery pair and adaptive worn transfer

The tighter full-battery run now completes in 1,122.087 s and its paired
comparison passes all declared outputs/events (401 common samples). Maximum
bus disagreement is 5.314e-6 V, current 9.953e-7 A, and switching-time
disagreement 2.046e-8 s. This seals that reduced full-battery/working-dump pair,
not the open/hot-dump cases or a real resistor/charger architecture.

The actual adaptive worn-pad mission also completes, in 538.619 s wall time:
holding authorization at 3.145397969 s, then the full unloading ramp and a
0.7 s isolated hold through 4.145397969 s. Paid-length change is 0.400371263 m.
All single-run checks pass with unchanged sources. The paired refinement and
fresh-process adaptive-tail restart remain separate, ongoing qualifications.
The earlier one-shot transfer failure remains unchanged. See
[continuous-cycle contract](n10-continuous-cycle-contract.md).

### Sealed sink campaign: two successful cases, two failed designs

`work/n10-sink-campaign-v1` is now sealed: all four temporal comparisons pass,
sources unchanged, 3,442.948 s campaign wall time (healthy normal reused).
Healthy and full-battery/working-dump missions complete. Full-battery/open-dump
and full-battery/initially-overheated-dump both reach the 80 V model-domain
terminal at approximately 1.267410639 s, before stopping/holding. Their paired
terminal-time disagreements are 1.068e-9 s and 1.648e-9 s. Numerical agreement
on those failed missions must never be presented as safe fault handling.

The next design question is whether two electrically independent dump branches,
each able to absorb the declared supported descent, can tolerate one unavailable
branch. This is distinct from claiming that a slower mechanical brake can
always save a very small DC bus capacitor. A whole-bank outage and common-mode
control/thermal failures remain separate counterexamples.

### Controller mismatch failures retained

On the absolute-epoch generator, zero loss compensation fails the declared
motor-stop window at 2.8 s (298.924 s wall); the doubled estimate also fails at
2.8 s (605.535 s wall). Both retain motor support and inhibit brake venting;
neither is a completed nominal mission or a brake-only stop. The doubled
estimate has 16.956 mm shortfall and 0.08424 / 0.06448 m/s paid/payload speed
at rejection. Records: `work/n10-uncompensated-adaptive-v1` and
`work/n10-double-loss-adaptive-v1`.

These expose dependence on exact loss inversion, not a fault repaired by
extending brake timing. The next control candidate should remove that dependence
with bounded integral error correction and explicit controller memory/anti-windup,
then be checked against a cheap reduced control reference before another costly
full plant trial. The original position/speed/energy gates stay unchanged.
