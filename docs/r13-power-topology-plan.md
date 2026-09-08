# Electrical topology events required by the joined reference

The fixed-topology powered trajectory is a prerequisite, not the fault seal.
The next layer must localize topology boundaries without losing the common
mechanical state or hiding discarded electrical energy.

| Boundary | Required state change | Must not be confused with |
|---|---|---|
| Battery discharge/charge current limit | Latch BMS opening; remove battery conductance, retain bus capacitor and motor branches | Zeroing motor current or bus voltage |
| Dump engagement/release | Change the explicit resistor branch with declared hysteresis | Clamping bus voltage |
| Control-power loss | Passive diode conduction or open motor branch according to current/back-EMF | Zero PWM, which retains a conducting inverter path |
| Motor isolation | Explicit snubber branch discharges inductive energy | Deleting inductive energy |
| Diode current reaches zero | Localize zero; select open/conducting branch based on back-EMF | Letting a passive diode source reverse current |
| Open branch reaches conduction voltage | Enter the permitted diode direction | Permanently disabling generation |

One fixed topology is used inside each accepted continuous interval. Each
threshold event needs a bracket, before/after topology, exact restart and a
separate numerical ledger for any residual-current projection. The threshold
is not a declaration of a measured VESC protection characteristic: these remain
explicit provisional circuit/design parameters.

The contact event solver already handles slip and stick within those intervals.
Electrical events must preserve that history and its clocks. When a commanded
clutch or brake capacity changes, static contact forces must be reselected under
the new simultaneous load, not retained from the previous command.

Required tests include both current signs, generating and motoring quadrants,
command loss versus power loss from the same state, disconnected battery with
charged bus, dump hysteresis, diode extinction/re-conduction, threshold-adjacent
restarts and independent timestep/event-tolerance refinement. Energy accounting
must include all physical heat and retain an actual voltage-boundary failure.
