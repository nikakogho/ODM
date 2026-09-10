# Nominal sequence correction: use the independent brake at capture

The old fixture waits 50 ms after receiver capture, ramps the clutch for 100 ms,
and reserves the independent brake for final hold. With a freely spinning drum
this deliberately leaves a large payout overrun. It is a useful overspooling
fault/adversarial case, not an obvious nominal control design to preserve.

New declared design iteration to test, without changing old gates/results:

1. Receiver capture signal starts an editable short brake delay and ramp.
2. Independent drum brake arrests payout while the drive/clutch synchronize.
3. Retain the brake through clutch engagement; release it for controlled
   retrieval only after the declared transition conditions are satisfied.
4. Keep the original final quiet-hold requirement and energy/geometry checks.

Start with the existing 10 Nm fixture brake, not an invented infinite stop.
If its stop distance or load is unsuitable, compare explicitly declared finite
capacities as design candidates. Timing, signal latency, brake torque/rise time,
thermal capacity and sensor failure must remain inputs and uncertainty cases.
This does not assert that the bought remote provides a receiver capture signal.
Additional sensing/control hardware is unbought and editable.

The current 100 N fixture is not the 120 kg-person duty. Brake sizing for full
body loads and physical commercial/manufactured feasibility remain separate
R06/R31/R32 tasks. The revised nominal sequence cannot excuse missing contact
physics in fault cases: preserve domain exits/failures and never show a
transparent crossing as a valid predicted trajectory.
