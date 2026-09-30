# N10D.2f.1 dump switching and fault-path contract

The legacy dump chooses its conducting branch from the voltage at interval
entry. One threshold without retained switch memory can repeatedly return the
same zero-time root. The next opt-in model owns hysteretic switch state, with
the existing circuit's turn-on voltage and a provisional 58 V turn-off voltage
(reference turn-on is 59 V). This is an assumed independently bus-powered dump
controller, not a claim about the bought inverter's internal hardware.

Preserve the existing resistor heat owner. An open fault removes that current
and heat path. A shorted-switch fault continuously connects the resistor through
a declared finite total fault-path resistance (provisional 0.05 ohm), not an
ideal zero-ohm short. No fuse-clearing time or component survival is invented.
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
