# N10D.2f.1 dump switching and fault-path contract

The legacy dump chooses its conducting branch from the voltage at interval
entry. One threshold without retained switch memory can repeatedly return the
same zero-time root. The next opt-in model owns hysteretic switch state, with
the existing circuit's turn-on voltage and a provisional 58 V turn-off voltage
(reference turn-on is 59 V). This is an assumed independently bus-powered dump
controller, not a claim about the bought inverter's internal hardware.

Preserve the existing resistor heat owner. An open fault removes that current
and heat path. A shorted-switch fault continuously connects the existing finite
dump resistor; it does not replace a 2 ohm resistor with an ideal short. The
initial planning idea of a 0.05 ohm fault path would instead represent a bypassed
resistor/wiring short and require a separate heat owner; that is not silently
merged with a shorted chopper switch. No fuse-clearing time or component survival is invented.
Fault selection and active switch memory survive restart.

When regeneration exceeds the declared bus-voltage domain, the opt-in stiff
runtime must localize the upper-voltage stop and report it as a limit outcome.
Trial evaluations needed to bracket the root are not accepted above-domain
trajectories. No clipping to the maximum voltage, energy deletion or force-free
motor reset may turn that outcome into a pass. The located terminal boundary
may be serialized but cannot be advanced as though operation remained valid.

Acceptance: independent RC decay for conducting and continuously shorted paths;
open-path zero-current/zero-heat check; exact switch topology/energy continuity;
on/off event timing and no zero-time chatter; retained physical current during
regeneration; overvoltage localization under open dump; source-bound restart;
time refinement and independent heat/energy checks. Keep earlier unchanged
legacy paths separate. Control-power loss/diode conduction is D.2f.2, not a
claim of this narrower dump correction. Wear and full service duty remain open.

## Public hardware sanity check, 30 September 2026

The manufacturer's [ODrive Regen Clamp datasheet](https://docs.odriverobotics.com/v/latest/hardware/regen-clamp-datasheet.html)
demonstrates a commercially documented external regenerative-energy path with
hysteresis and resistor-temperature protection. It is **not selected here**:
its 58 V maximum DC specification is below the candidate 14S battery's 58.8 V
full voltage. Its switching thresholds are referenced to upstream voltage,
unlike the absolute-voltage reduced chopper proposed above. Substitution would
require a different model and compatible system voltage, not relabelling it.
The datasheet also disables braking on resistor overtemperature, so thermal
protection itself can remove an energy sink. No availability, price, full-load
thermal qualification or compatibility with the bought VESC is claimed.

Other primary-source examples also require screening, not automatic selection:
[AMC SRST70](https://www.a-m-c.com/product/srst70/) lists 70 V clamping, 95 W
rated dissipation and 385 g; [Nanotec BC72-50](https://www.nanotec.com/us/en/products/10754-brake-chopper)
lists 12–75 V operation, up to 100 W with an external resistor and 1000 W for
one second. Neither rating establishes continuous absorption of the roughly
860 W gravitational power of a 175 kg assembly descending at 0.5 m/s. Actual
regenerated electrical power differs because drivetrain losses consume some
energy. Short-stop and continuous-descent sizing must remain distinct. No price,
availability, burst repetition rating or installation qualification is claimed.

## Joined checkpoint

The opt-in `dump` model now retains hysteretic switch/fault memory and uses the
same physical resistor and existing dump heat owner. The common stiff runtime
returns at on/off transitions and updates the switch without resetting current,
voltage or mechanical state. Open and shorted-switch faults alter actual current
and heat; they are not display-only flags. Restart includes fault commands and
switch memory. The legacy threshold-only path remains separately available.

The opt-in overvoltage event localizes the declared model limit (80 V in these
reference tests). This is a model-domain stop, not the rating of the bought
controller. Its terminal state can be saved/restored; further advancement is
explicitly rejected. Only floating-point-scale root canonicalization is allowed,
and its energy correction is recorded. No above-limit trial is credited as an
accepted trajectory.

`work/n10-dump-join-tests-v1`: 49 selected checks pass, no failures/errors/skips,
unchanged sources, 210.761 s including compilation. The five new tests include
analytic RC discharge at two tolerances, no repeated zero-time off transition,
open/shorted switch, actual rotor-regeneration on/off events, an open-dump
overvoltage stop at two tolerances, and exact switch/fault/terminal-state restart.

Still open: control-power-loss diode conduction (D.2f.2), automatic dump thermal
trip/recovery, contactor/wiring faults beyond the named paths, brake wear and
longer service/thermal duty. A functioning dump is not assumed to survive any
unmodelled fault or temperature, and N10 overall is not complete.
