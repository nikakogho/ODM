# Finite caliper-body heat: prepared port, not yet a runtime pass

The current long service campaign still uses ambient chamber cooling. It is
not changed while running. Before repeated-duty qualification, each physical
caliper needs a finite thermal store: the active and stowed calipers cannot
silently share an infinite bath or instantly equalize with one another.

`scripts/n10_caliper_body_heat.py` is an adapter around the existing bank law,
not a new pneumatic solver. It retains all gas, valve, pressure, piston and
export states, and appends one excess-energy store per caliper plus a signed
ambient export. Capacities and ambient conductances must be supplied explicitly.

For caliper i, with body energy E, heat capacity C and ambient temperature Ta:

    Tb = Ta + E/C
    Qgas = Ggas * (Tb - Tg)
    Qambient = Gambient * (Tb - Ta)
    dE/dt = -Qgas + piston_dissipation - Qambient

The original chamber-to-ambient exchange is replaced by Qgas. The old export
ledger no longer receives that exchange or piston damper/stop/pad dissipation;
the latter heats this body exactly once. Accumulated historical exports are
not reset. All other bank rates are unchanged. Adding the body and ambient
rates to the corrected gas/export rates gives exactly the original energy
balance, including externally supplied valve-pilot power.

Disc-friction heat remains with the existing separate brake thermal owner.
No disc-to-caliper conductance, instantaneous thermal contact or measured
seal temperature is assumed. This missing path must be explicitly chosen and
bounded before treating the model as a detailed brake assembly. The nominal
motor-stop/static-hold scenario has negligible disc friction, but fault stops
and repeated duty cannot inherit that simplification without checking it.

## Verification and retained failure

`work/n10-caliper-body-heat-tests-v2`: **11 selected tests pass**, 0.662 s,
unchanged sources. New checks cover closed-form two-capacity relaxation,
hot/cold signed exchange, separate body responses, unchanged mass/mechanical
rates, actual bank energy derivatives at two perturbations, and exact transfer
of damping heat without duplication. Invalid capacities, missing owners,
negative dissipation and nonphysical temperatures reject.

V1 remains failed: its test incorrectly expected zero bank energy derivative
while the external source supplied 8.88889 W of valve-pilot power. The corrected
test subtracts that existing source; no physical equation or error tolerance
was changed to repair the assertion.

## Next join

After the current frozen mission/refinement/replay checkpoint:

1. Add an opt-in bank parameter and explicit state layout, strict restart,
   derivative scales and signed-ledger handling to the common runtime.
2. Initialize all bodies from explicit temperatures; do not refill gas or
   reset them when reversing motion or repeating cycles.
3. Keep the ordinary bank path bit-for-bit unchanged when disabled. Require
   actual shared-RHS power closure, passive exchange and strict full-state replay.
4. Rerun the release/move/stop/hold case and its refinement with finite bodies.
   Then run reversal, application faults and repeated duty with carried stores.
5. Bound heat capacity/conductance and disc-body heat paths using the same
   part inventory; mark assumed fractions and public-data gaps explicitly.

This prepared port is not common-runtime integration, a completed cycle,
endurance evidence, a calibrated temperature prediction or hardware approval.
